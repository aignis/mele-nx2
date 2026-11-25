/* Freestanding libm for the guest (P-D36).
 *
 * The math imports (sin, cos, pow, atan2, ...) used to fall through to `return 0` in
 * hle_dispatch. They return in XMM0, which the shim never wrote, so sin(x) returned x.
 * The trampoline now captures XMM0-XMM7 (call.args[22 + 2*i] = low 64 bits of XMMi) and
 * loads d0 from the activation-local result when result.fp_set is non-zero.
 *
 * Accuracy target: ~1 ulp-class double results on the reduced ranges (Taylor/atanh series
 * with argument reduction), more than enough for float callers. No errno, no exceptions.
 * Tested on the host against the system libm: tests/hle/libm_test.c. */
#include <stdint.h>
#include "hle_call.h"
#include "../switch/source/lift_guest_write.h"

extern uint8_t guest[];

static double bits2d(uint64_t b) { double d; __builtin_memcpy(&d, &b, 8); return d; }
static uint64_t d2bits(double d) { uint64_t b; __builtin_memcpy(&b, &d, 8); return b; }
static float bits2f(uint32_t b) { float f; __builtin_memcpy(&f, &b, 4); return f; }
static uint32_t f2bits(float f) { uint32_t b; __builtin_memcpy(&b, &f, 4); return b; }

#define M_PI_    3.14159265358979323846
#define M_PI_2_  1.57079632679489661923
#define M_LN2_   0.69314718055994530942
#define M_LN10_  2.30258509299404568402

static int m_isnan(double x) { return x != x; }
static int m_isinf(double x) { return (d2bits(x) & 0x7fffffffffffffffull) == 0x7ff0000000000000ull; }
static double m_fabs(double x) { return bits2d(d2bits(x) & 0x7fffffffffffffffull); }

double mth_sqrt(double x) {
#if defined(__aarch64__)
    double r;
    __asm__("fsqrt %d0, %d1" : "=w"(r) : "w"(x));
    return r;
#else
    if (x <= 0) return x == 0 ? x : bits2d(0x7ff8000000000000ull);
    double r = x > 1 ? x : 1;
    for (int i = 0; i < 80; i++) r = 0.5 * (r + x / r);
    return r;
#endif
}
static double m_trunc(double x) {
    if (m_fabs(x) >= 4503599627370496.0 || m_isnan(x)) return x;   /* 2^52 */
    return (double)(int64_t)x;
}
static double m_floor(double x) { double t = m_trunc(x); return t > x ? t - 1 : t; }
static double m_round(double x) { return x < 0 ? -m_floor(-x + 0.5) : m_floor(x + 0.5); }

static double m_ldexp(double x, int n) {
    if (x == 0 || m_isnan(x) || m_isinf(x)) return x;
    while (n > 1000) { x *= 0x1p1000; n -= 1000; }
    while (n < -1000) { x *= 0x1p-1000; n += 1000; }
    /* 2^n as a double (n in [-1022, 1023]); subnormal tails handled by two steps */
    if (n < -1022) { x *= 0x1p-1022; n += 1022; }
    return x * bits2d((uint64_t)(n + 1023) << 52);
}
static double m_frexp(double x, int *e) {
    *e = 0;
    if (x == 0 || m_isnan(x) || m_isinf(x)) return x;
    uint64_t b = d2bits(x);
    int ex = (int)((b >> 52) & 0x7ff);
    if (ex == 0) { x *= 0x1p64; b = d2bits(x); ex = (int)((b >> 52) & 0x7ff) - 64; }
    *e = ex - 1022;
    return bits2d((b & 0x800fffffffffffffull) | (1022ull << 52));
}

/* sin/cos on |r| <= pi/4 */
static double k_sin(double r) {
    double r2 = r * r, t = r, s = r;
    for (int n = 1; n <= 10; n++) { t *= -r2 / ((2 * n) * (2 * n + 1)); s += t; }
    return s;
}
static double k_cos(double r) {
    double r2 = r * r, t = 1, s = 1;
    for (int n = 1; n <= 10; n++) { t *= -r2 / ((2 * n - 1) * (2 * n)); s += t; }
    return s;
}
/* x = k*pi/2 + r; returns r, *q = k mod 4 */
static double m_reduce(double x, int *q) {
    double k = m_round(x * (1.0 / M_PI_2_));
    /* pi/2 split in three parts for Cody-Waite reduction */
    const double p1 = 1.57079632673412561417e+00, p2 = 6.07710050650619224932e-11,
                 p3 = 2.02226624879595063154e-21;
    double r = ((x - k * p1) - k * p2) - k * p3;
    int64_t ki = (int64_t)k;
    *q = (int)(ki & 3);
    return r;
}
double mth_sin(double x) {
    if (m_isnan(x) || m_isinf(x)) return bits2d(0x7ff8000000000000ull);
    int q; double r = m_reduce(x, &q);
    switch (q) { case 0: return k_sin(r); case 1: return k_cos(r); case 2: return -k_sin(r); default: return -k_cos(r); }
}
double mth_cos(double x) {
    if (m_isnan(x) || m_isinf(x)) return bits2d(0x7ff8000000000000ull);
    int q; double r = m_reduce(x, &q);
    switch (q) { case 0: return k_cos(r); case 1: return -k_sin(r); case 2: return -k_cos(r); default: return k_sin(r); }
}
double mth_tan(double x) { return mth_sin(x) / mth_cos(x); }

/* atan on |x| <= tan(pi/12): series */
static double k_atan(double x) {
    double x2 = x * x, t = x, s = x;
    for (int n = 1; n <= 30; n++) { t *= -x2; s += t / (2 * n + 1); }
    return s;
}
double mth_atan(double x) {
    if (m_isnan(x)) return x;
    int neg = x < 0;
    if (neg) x = -x;
    double r, off = 0;
    int inv = 0;
    if (x > 1) { x = 1 / x; inv = 1; }
    /* atan(x) = pi/6 + atan((x - 1/sqrt3) / (1 + x/sqrt3)) for x > tan(pi/12) */
    const double t12 = 0.26794919243112270647, isq3 = 0.57735026918962576451;
    if (x > t12) { x = (x - isq3) / (1 + x * isq3); off = M_PI_ / 6; }
    r = off + k_atan(x);
    if (inv) r = M_PI_2_ - r;
    return neg ? -r : r;
}
double mth_atan2(double y, double x) {
    if (m_isnan(x) || m_isnan(y)) return x + y;
    if (x == 0) {
        if (y == 0) return (d2bits(x) >> 63) ? ((d2bits(y) >> 63) ? -M_PI_ : M_PI_) : y;
        return y > 0 ? M_PI_2_ : -M_PI_2_;
    }
    if (m_isinf(x) && m_isinf(y)) {
        double a = x > 0 ? M_PI_ / 4 : 3 * M_PI_ / 4;
        return y > 0 ? a : -a;
    }
    double a = mth_atan(y / x);
    if (x < 0) a += ((d2bits(y) >> 63) ? -M_PI_ : M_PI_);
    return a;
}
double mth_asin(double x) {
    if (x > 1 || x < -1) return bits2d(0x7ff8000000000000ull);
    return mth_atan2(x, mth_sqrt((1 - x) * (1 + x)));
}
double mth_acos(double x) {
    if (x > 1 || x < -1) return bits2d(0x7ff8000000000000ull);
    return mth_atan2(mth_sqrt((1 - x) * (1 + x)), x);
}

double mth_exp(double x) {
    if (m_isnan(x)) return x;
    if (x > 709.78) return bits2d(0x7ff0000000000000ull);
    if (x < -745.2) return 0;
    double k = m_round(x / M_LN2_);
    const double l1 = 6.93147180369123816490e-01, l2 = 1.90821492927058770002e-10;
    double r = (x - k * l1) - k * l2;            /* |r| <= ln2/2 */
    double t = 1, s = 1;
    for (int n = 1; n <= 18; n++) { t *= r / n; s += t; }
    return m_ldexp(s, (int)k);
}
double mth_log(double x) {
    if (m_isnan(x) || x < 0) return bits2d(0x7ff8000000000000ull);
    if (x == 0) return bits2d(0xfff0000000000000ull);
    if (m_isinf(x)) return x;
    int e;
    double m = m_frexp(x, &e);                    /* m in [0.5, 1) */
    if (m < 0.70710678118654752440) { m *= 2; e--; }
    double z = (m - 1) / (m + 1), z2 = z * z, t = z, s = z;
    for (int n = 1; n <= 30; n++) { t *= z2; s += t / (2 * n + 1); }
    return 2 * s + e * M_LN2_;
}
double mth_log10(double x) { return mth_log(x) / M_LN10_; }
double mth_pow(double x, double y) {
    if (y == 0) return 1;
    if (m_isnan(x) || m_isnan(y)) return x + y;
    if (x == 1) return 1;
    double yi = m_trunc(y);
    int y_int = yi == y, y_odd = y_int && m_fabs(y) < 9007199254740992.0 && ((int64_t)yi & 1);
    if (x == 0) {
        if (y < 0) return bits2d(0x7ff0000000000000ull | (y_odd ? (d2bits(x) & 0x8000000000000000ull) : 0));
        return y_odd ? x : 0;
    }
    if (x < 0) {
        if (!y_int) return bits2d(0x7ff8000000000000ull);
        double r = mth_exp(y * mth_log(-x));
        return y_odd ? -r : r;
    }
    /* small integer exponents exactly, like most libms do for common cases */
    if (y_int && m_fabs(y) <= 64) {
        double r = 1, b = x;
        int64_t n = (int64_t)m_fabs(y);
        while (n) { if (n & 1) r *= b; b *= b; n >>= 1; }
        return y < 0 ? 1 / r : r;
    }
    return mth_exp(y * mth_log(x));
}
double mth_fmod(double x, double y) {
    if (y == 0 || m_isnan(x) || m_isnan(y) || m_isinf(x)) return bits2d(0x7ff8000000000000ull);
    if (m_isinf(y)) return x;
    double ay = m_fabs(y), ax = m_fabs(x), r = ax;
    if (ax < ay) return x;
    /* long division by doubling: exact for representable values */
    while (r >= ay) {
        double d = ay;
        while (d * 2 <= r && d * 2 > d) d *= 2;
        r -= d;
    }
    return x < 0 ? -r : r;
}

/* decimal string -> double (strtod/atof/wcstod). wide: chars are 2 bytes. */
static double m_strtod(uint64_t s, int wide, uint64_t *endp, uint64_t gsize) {
#define CH(i) ((s + (uint64_t)(i) * (wide ? 2u : 1u) + (wide ? 2u : 1u) <= gsize) ? \
               (wide ? *(uint16_t *)(void *)(guest + s + (uint64_t)(i) * 2u) : guest[s + (uint64_t)(i)]) : 0u)
    uint64_t i = 0;
    while (CH(i) == ' ' || (CH(i) >= 9 && CH(i) <= 13)) i++;
    int neg = 0;
    if (CH(i) == '+' || CH(i) == '-') { neg = CH(i) == '-'; i++; }
    uint64_t start = i;
    double v = 0;
    int digits = 0, exp10 = 0;
    while (CH(i) >= '0' && CH(i) <= '9') { v = v * 10 + (CH(i) - '0'); i++; digits++; }
    if (CH(i) == '.') {
        i++;
        while (CH(i) >= '0' && CH(i) <= '9') { v = v * 10 + (CH(i) - '0'); exp10--; i++; digits++; }
    }
    if (!digits) { if (endp) *endp = s; return 0; }
    if ((CH(i) | 32) == 'e') {
        uint64_t j = i + 1;
        int eneg = 0, ev = 0, ed = 0;
        if (CH(j) == '+' || CH(j) == '-') { eneg = CH(j) == '-'; j++; }
        while (CH(j) >= '0' && CH(j) <= '9') { if (ev < 10000) ev = ev * 10 + (int)(CH(j) - '0'); j++; ed++; }
        if (ed) { exp10 += eneg ? -ev : ev; i = j; }
    }
    (void)start;
    if (exp10) {
        double p = 1, b = 10;
        int n = exp10 < 0 ? -exp10 : exp10;
        while (n) { if (n & 1) p *= b; b *= b; n >>= 1; }
        v = exp10 < 0 ? v / p : v * p;
    }
    if (endp) *endp = s + i * (wide ? 2u : 1u);
    return neg ? -v : v;
#undef CH
}

static int m_streq(const char *a, const char *b) {
    while (*a && *a == *b) { a++; b++; }
    return *a == *b;
}

/* Publish scalar outputs without a service lock. Overlapping sin/cos outputs
 * share one reservation so readback cannot split their ordered stores. Disjoint
 * outputs retain two exact ranges and never hold nested reservations. */
static int m_output_ok(uint64_t address, uint64_t bytes, uint64_t gsize) {
    return address && address < gsize && bytes <= gsize - address;
}
static void m_publish(uint64_t address, const void *value, uint64_t bytes, uint64_t gsize) {
    if (!m_output_ok(address, bytes, gsize)) return;
    uint64_t token = lift_guest_write_begin(address, bytes);
    __builtin_memcpy(guest + address, value, bytes);
    lift_guest_write_end(token);
}
static void m_publish_pair(uint64_t a, uint64_t b, const void *s, const void *c,
                           uint64_t bytes, uint64_t gsize) {
    uint64_t first = a < b ? a : b, last = a < b ? b : a;
    if (m_output_ok(a, bytes, gsize) && m_output_ok(b, bytes, gsize) && last - first < bytes) {
        uint64_t token = lift_guest_write_begin(first, last - first + bytes);
        __builtin_memcpy(guest + a, s, bytes);
        __builtin_memcpy(guest + b, c, bytes);
        lift_guest_write_end(token);
    } else {
        m_publish(a, s, bytes, gsize);
        m_publish(b, c, bytes, gsize);
    }
}

/* Returns 1 when `name` is a math import it handled; *ret is the integer return (RAX). */
int me1_math_dispatch_frame(const char *name, const uint64_t *a, uint64_t *ret, uint64_t gsize, LiftHleResult *result) {
    const uint64_t rdi = a[5], rsi = a[4];
    double x0 = bits2d(a[22]), x1 = bits2d(a[24]);
    float f0 = bits2f((uint32_t)a[22]), f1 = bits2f((uint32_t)a[24]);
    int is_f = 0;
    double r = 0;
    *ret = 0;
#define EQ(s) m_streq(name, s)
#define D1(nm, fn) if (EQ(nm)) { r = fn(x0); goto out_d; } if (EQ(nm "f")) { r = fn((double)f0); is_f = 1; goto out_d; }
    D1("sin", mth_sin) D1("cos", mth_cos) D1("tan", mth_tan) D1("asin", mth_asin)
    D1("acos", mth_acos) D1("atan", mth_atan) D1("exp", mth_exp) D1("log", mth_log)
    D1("log10", mth_log10) D1("sqrt", mth_sqrt) D1("floor", m_floor) D1("round", m_round)
    D1("trunc", m_trunc)
    if (EQ("atan2")) { r = mth_atan2(x0, x1); goto out_d; }
    if (EQ("atan2f")) { r = mth_atan2(f0, f1); is_f = 1; goto out_d; }
    if (EQ("pow")) { r = mth_pow(x0, x1); goto out_d; }
    if (EQ("powf")) { r = mth_pow(f0, f1); is_f = 1; goto out_d; }
    if (EQ("fmod")) { r = mth_fmod(x0, x1); goto out_d; }
    if (EQ("fmodf")) { r = mth_fmod(f0, f1); is_f = 1; goto out_d; }
    if (EQ("exp2f")) { r = mth_exp((double)f0 * M_LN2_); is_f = 1; goto out_d; }
    if (EQ("exp2")) { r = mth_exp(x0 * M_LN2_); goto out_d; }
    if (EQ("ceil")) { r = -m_floor(-x0); goto out_d; }
    if (EQ("ceilf")) { r = -m_floor(-(double)f0); is_f = 1; goto out_d; }
    if (EQ("fabs")) { r = m_fabs(x0); goto out_d; }
    if (EQ("fabsf")) { r = m_fabs(f0); is_f = 1; goto out_d; }
    if (EQ("ldexp")) { r = m_ldexp(x0, (int)(int32_t)rdi); goto out_d; }
    if (EQ("ldexpf")) { r = m_ldexp(f0, (int)(int32_t)rdi); is_f = 1; goto out_d; }
    if (EQ("frexp") || EQ("frexpf")) {
        int e;
        is_f = EQ("frexpf");
        r = m_frexp(is_f ? (double)f0 : x0, &e);
        int32_t output = e;
        m_publish(rdi, &output, 4, gsize);
        goto out_d;
    }
    if (EQ("modf") || EQ("modff")) {
        is_f = EQ("modff");
        double v = is_f ? (double)f0 : x0, ip = m_trunc(v);
        if (is_f) {
            uint32_t output = f2bits((float)ip);
            m_publish(rdi, &output, 4, gsize);
        } else {
            uint64_t output = d2bits(ip);
            m_publish(rdi, &output, 8, gsize);
        }
        r = m_isinf(v) ? 0 : v - ip;
        goto out_d;
    }
    if (EQ("sincos") || EQ("sincosf")) {
        is_f = EQ("sincosf");
        double v = is_f ? (double)f0 : x0, s = mth_sin(v), c = mth_cos(v);
        if (is_f) {
            uint32_t sine = f2bits((float)s), cosine = f2bits((float)c);
            m_publish_pair(rdi, rsi, &sine, &cosine, 4, gsize);
        } else {
            uint64_t sine = d2bits(s), cosine = d2bits(c);
            m_publish_pair(rdi, rsi, &sine, &cosine, 8, gsize);
        }
        return 1;   /* void */
    }
    if (EQ("__isnanf")) { *ret = f0 != f0; return 1; }
    if (EQ("__isfinitef")) { *ret = !(f0 != f0) && !m_isinf(f0); return 1; }
    if (EQ("__isnan")) { *ret = m_isnan(x0); return 1; }
    if (EQ("__isfinite")) { *ret = !m_isnan(x0) && !m_isinf(x0); return 1; }
    if (EQ("atof")) { r = m_strtod(rdi, 0, 0, gsize); goto out_d; }
    if (EQ("strtod") || EQ("wcstod") || EQ("strtof")) {
        uint64_t end = 0;
        r = m_strtod(rdi, EQ("wcstod"), &end, gsize);
        /* Parse into host state first. No lease for a null or invalid endptr;
         * use subtraction so an address near UINT64_MAX cannot wrap the check. */
        if (rsi && rsi < gsize && 8 <= gsize - rsi) {
            uint64_t token = lift_guest_write_begin(rsi, 8);
            *(uint64_t *)(void *)(guest + rsi) = end;
            lift_guest_write_end(token);
        }
        if (EQ("strtof")) is_f = 1;
        goto out_d;
    }
    if (EQ("abs")) { int32_t v = (int32_t)rdi; *ret = (uint32_t)(v < 0 ? -v : v); return 1; }
    if (EQ("labs") || EQ("llabs")) { int64_t v = (int64_t)rdi; *ret = (uint64_t)(v < 0 ? -v : v); return 1; }
    return 0;
#undef D1
#undef EQ
out_d:
    result->fp_bits = is_f ? (uint64_t)f2bits((float)r) : d2bits(r);
    result->fp_set = 1;
    return 1;
}

/* Integer-only legacy C callers still have an activation-local result object. */
int me1_math_dispatch(const char *name,const uint64_t *a,uint64_t *ret,uint64_t size) {
    LiftHleResult local={0};return me1_math_dispatch_frame(name,a,ret,size,&local);
}
