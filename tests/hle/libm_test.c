/* Host test: runtime/bare/libm_shims.c against the system libm (P-D36).
 *   clang -std=c11 -O1 tests/hle/libm_test.c runtime/bare/libm_shims.c -o out/libm_test.exe */
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

uint8_t guest[1 << 20];
uint64_t shim_fret_bits, shim_fret_set;
int me1_math_dispatch(const char *name, const uint64_t *a, uint64_t *ret, uint64_t gsize);

static int fails, checks;
static double call1(const char *n, double x, double y) {
    uint64_t a[40] = {0}, ret;
    memcpy(&a[22], &x, 8);
    memcpy(&a[24], &y, 8);
    shim_fret_set = 0;
    me1_math_dispatch(n, a, &ret, sizeof guest);
    double r;
    memcpy(&r, &shim_fret_bits, 8);
    return r;
}
static void cmp(const char *n, double x, double y, double got, double want) {
    double err = fabs(got - want), tol = 1e-13 * (fabs(want) > 1 ? fabs(want) : 1);
    checks++;
    if (!(err <= tol) && !(isnan(got) && isnan(want)) && !(isinf(got) && got == want)) {
        printf("FAIL %s(%g, %g) got %.17g want %.17g\n", n, x, y, got, want);
        fails++;
    }
}
int main(void) {
    const double xs[] = {0, 1e-9, 0.1, 0.5, 0.7853981, 1, 1.5707963, 2, 3, 3.14159265, 10, 100, -0.3, -2.5, 1000.25, 12345.678};
    for (unsigned i = 0; i < sizeof xs / sizeof xs[0]; i++) {
        double x = xs[i];
        cmp("sin", x, 0, call1("sin", x, 0), sin(x));
        cmp("cos", x, 0, call1("cos", x, 0), cos(x));
        cmp("atan", x, 0, call1("atan", x, 0), atan(x));
        cmp("exp", x / 10, 0, call1("exp", x / 10, 0), exp(x / 10));
        if (x > 0) cmp("log", x, 0, call1("log", x, 0), log(x));
        if (x > 0) cmp("log10", x, 0, call1("log10", x, 0), log10(x));
        if (fabs(x) <= 1) { cmp("asin", x, 0, call1("asin", x, 0), asin(x)); cmp("acos", x, 0, call1("acos", x, 0), acos(x)); }
        for (unsigned j = 0; j < 6; j++) {
            double y = xs[j * 2 + 1] - 1.2;
            cmp("atan2", x, y, call1("atan2", x, y), atan2(x, y));
            if (x > 0) cmp("pow", x, y, call1("pow", x, y), pow(x, y));
            if (y != 0) cmp("fmod", x, y, call1("fmod", x, y), fmod(x, y));
        }
    }
    cmp("pow", -2, 3, call1("pow", -2, 3), -8);
    cmp("pow", 2, 10, call1("pow", 2, 10), 1024);
    /* float variant: result in the low 32 bits */
    {
        uint64_t a[40] = {0}, ret;
        float f = 0.5f, out;
        memcpy(&a[22], &f, 4);
        me1_math_dispatch("sinf", a, &ret, sizeof guest);
        memcpy(&out, &shim_fret_bits, 4);
        checks++;
        if (fabsf(out - sinf(0.5f)) > 1e-7f) { printf("FAIL sinf got %g\n", out); fails++; }
    }
    /* strtod on a guest string */
    {
        const char *s = "  -12.5e2xyz";
        memcpy(guest + 100, s, strlen(s) + 1);
        uint64_t a[40] = {0}, ret;
        a[5] = 100; a[4] = 200;
        me1_math_dispatch("strtod", a, &ret, sizeof guest);
        double r; memcpy(&r, &shim_fret_bits, 8);
        uint64_t end; memcpy(&end, guest + 200, 8);
        checks++;
        if (r != -1250.0 || end != 100 + 9) { printf("FAIL strtod got %g end %llu\n", r, (unsigned long long)end); fails++; }
    }
    printf("%d checks, %d failures\nRESULT: %s\n", checks, fails, fails ? "FAIL" : "PASS");
    return fails != 0;
}
