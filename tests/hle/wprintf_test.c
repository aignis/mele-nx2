/* Host test for the guest wide printf in runtime/bare/libc_shims.c (P-D35).
 *   clang -std=c11 -O1 tests/hle/wprintf_test.c runtime/bare/libc_shims.c -o out/wprintf_test.exe
 * Builds a System V va_list in guest memory exactly as the caller would, invokes
 * hle_dispatch("vsnwprintf_s"/"swprintf") and compares the UTF-16 output. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>

uint8_t guest[96u * 1024u * 1024u];
extern uint64_t hle_dispatch(const char *, const uint64_t *);

static uint64_t top = 0x01000000;
static uint64_t put_w(const char *s) {          /* ASCII -> UTF-16 in guest memory */
    uint64_t at = top;
    size_t n = strlen(s);
    for (size_t i = 0; i <= n; i++) { guest[at + 2 * i] = (uint8_t)s[i]; guest[at + 2 * i + 1] = 0; }
    top += (n + 1) * 2 + 16;
    return at;
}
static uint64_t put_a(const char *s) {
    uint64_t at = top;
    memcpy(guest + at, s, strlen(s) + 1);
    top += strlen(s) + 17;
    return at;
}
static int fails;
static void check(const char *label, uint64_t buf, const char *want, uint64_t ret, uint64_t want_ret) {
    char got[512];
    size_t i = 0;
    for (; i < sizeof got - 1; i++) {
        uint16_t c = *(uint16_t *)(guest + buf + 2 * i);
        if (!c) break;
        got[i] = (char)c;
    }
    got[i] = 0;
    int ok = strcmp(got, want) == 0 && ret == want_ret;
    printf("%-22s %s  got \"%s\" ret=%llu\n", label, ok ? "PASS" : "FAIL", got, (unsigned long long)ret);
    if (!ok) { printf("%22s       want \"%s\" ret=%llu\n", "", want, (unsigned long long)want_ret); fails++; }
}

/* va_list with ngp integer args in the register save area and nfp doubles. */
static uint64_t make_va(const uint64_t *gp, int ngp, const double *fp, int nfp) {
    uint64_t rsa = top; top += 176 + 16;
    uint64_t ovf = top; top += 256;
    uint64_t va = top; top += 32;
    for (int i = 0; i < ngp && i < 6; i++) memcpy(guest + rsa + 8 * i, &gp[i], 8);
    for (int i = 6; i < ngp; i++) memcpy(guest + ovf + 8 * (i - 6), &gp[i], 8);
    for (int i = 0; i < nfp; i++) memcpy(guest + rsa + 48 + 16 * i, &fp[i], 8);
    uint32_t gpo = 0, fpo = 48;
    memcpy(guest + va, &gpo, 4);
    memcpy(guest + va + 4, &fpo, 4);
    memcpy(guest + va + 8, &ovf, 8);
    memcpy(guest + va + 16, &rsa, 8);
    return va;
}
static uint64_t vsn(uint64_t buf, uint64_t n, uint64_t fmt, uint64_t va) {
    uint64_t a[40] = {0};
    a[5] = buf; a[4] = n; a[3] = fmt; a[2] = va;
    return hle_dispatch("vsnwprintf_s", a);
}

int main(void) {
    uint64_t buf = 0x02000000;
    {
        uint64_t gp[] = { put_w("CookedOrbis"), put_w("Startup"), put_w("xxx") };
        uint64_t r = vsn(buf, 256, put_w("/app0/%s/%s.%s"), make_va(gp, 3, 0, 0));
        check("wide %s path", buf, "/app0/CookedOrbis/Startup.xxx", r, 29);
    }
    {
        uint64_t gp[] = { put_a("narrow") };
        uint64_t r = vsn(buf, 256, put_w("[%s]"), make_va(gp, 1, 0, 0));
        check("narrow %s autodetect", buf, "[narrow]", r, 8);
    }
    {
        uint64_t gp[] = { (uint64_t)(int64_t)-42, 255, 7, 0xdeadbeef };
        uint64_t r = vsn(buf, 256, put_w("%d %x %03i %08X"), make_va(gp, 4, 0, 0));
        check("ints", buf, "-42 ff 007 DEADBEEF", r, 19);
    }
    {
        double fp[] = { 3.14159, 0.5 };
        uint64_t r = vsn(buf, 256, put_w("%.2f %f"), make_va(0, 0, fp, 2));
        check("floats", buf, "3.14 0.500000", r, 13);
    }
    {
        uint64_t gp[] = { 1, 2, 3, 4, 5, 6, 7, 8 };   /* 7 and 8 come from overflow_arg_area */
        uint64_t r = vsn(buf, 256, put_w("%d%d%d%d%d%d%d%d"), make_va(gp, 8, 0, 0));
        check("overflow area", buf, "12345678", r, 8);
    }
    {
        uint64_t gp[] = { put_w("abcdefgh") };
        uint64_t r = vsn(buf, 5, put_w("%s"), make_va(gp, 1, 0, 0));
        check("truncation n=5", buf, "abcd", r, 8);
    }
    {
        uint64_t gp[] = { 5, put_w("ab") };
        uint64_t r = vsn(buf, 64, put_w("<%-*s>%%"), make_va(gp, 2, 0, 0));
        check("width * and %%", buf, "<ab   >%", r, 8);
    }
    {
        uint64_t a[40] = {0};
        a[5] = buf; a[4] = 64; a[3] = put_w("%s=%d"); a[2] = put_w("Key"); a[10] = 12;
        uint64_t r = hle_dispatch("swprintf", a);
        check("swprintf variadic", buf, "Key=12", r, 6);
    }
    /* string / ctype / parsing shims added in P-D35 */
    {
        uint64_t a[40] = {0};
        uint64_t h = put_w("/app0/BioGame/CookedOrbis"), n = put_w("Cooked");
        a[5] = h; a[4] = n;
        uint64_t r = hle_dispatch("wcsstr", a);
        printf("%-22s %s\n", "wcsstr", r == h + 14 * 2 ? "PASS" : "FAIL"); fails += r != h + 14 * 2;
        a[5] = h; a[4] = '/';
        r = hle_dispatch("wcsrchr", a);
        printf("%-22s %s\n", "wcsrchr", r == h + 13 * 2 ? "PASS" : "FAIL"); fails += r != h + 13 * 2;
        uint64_t d = put_w("BioGame\0________________"), t = put_w("/Cooked");
        a[5] = d; a[4] = t;
        hle_dispatch("wcscat", a);
        check("wcscat", d, "BioGame/Cooked", 0, 0);
        a[5] = 'B'; a[4] = 1;
        r = hle_dispatch("_Towctrans", a);
        printf("%-22s %s\n", "_Towctrans lower", r == 'b' ? "PASS" : "FAIL"); fails += r != 'b';
        r = hle_dispatch("_Getptolower", a);
        int16_t lo = *(int16_t *)(guest + r + 2 * 'G');
        int16_t eof = *(int16_t *)(guest + r - 2);
        printf("%-22s %s\n", "_Getptolower", (lo == 'g' && eof == -1) ? "PASS" : "FAIL"); fails += !(lo == 'g' && eof == -1);
        r = hle_dispatch("_Getpctype", a);
        int16_t f = *(int16_t *)(guest + r + 2 * 'a');
        printf("%-22s %s\n", "_Getpctype", (f & 0x10) && (f & 0x01) ? "PASS" : "FAIL"); fails += !((f & 0x10) && (f & 0x01));
        uint64_t num = put_a("  -0x1F rest"), endp = top; top += 16;
        a[5] = num; a[4] = endp; a[3] = 0;
        r = hle_dispatch("strtol", a);
        uint64_t e = *(uint64_t *)(guest + endp);
        printf("%-22s %s\n", "strtol", ((int64_t)r == -31 && e == num + 7) ? "PASS" : "FAIL"); fails += !((int64_t)r == -31 && e == num + 7);
        uint64_t s = put_a("a,b"); a[5] = s; a[4] = ',';
        r = hle_dispatch("strchr", a);
        printf("%-22s %s\n", "strchr", r == s + 1 ? "PASS" : "FAIL"); fails += r != s + 1;
    }
    /* narrow snprintf (P-D36) */
    {
        uint64_t a[40] = {0};
        uint64_t dst = 0x02100000;
        a[5] = dst; a[4] = 64; a[3] = put_a("%s-%04d-%x"); a[2] = put_a("abc"); a[10] = 42; a[11] = 255;
        uint64_t r = hle_dispatch("snprintf", a);
        int ok = strcmp((char *)guest + dst, "abc-0042-ff") == 0 && r == 11;
        printf("%-22s %s  got \"%s\"\n", "snprintf narrow", ok ? "PASS" : "FAIL", (char *)guest + dst);
        fails += !ok;
    }
    /* mutexes (P-D36): static initializer, recursion, trylock, unlock */
    {
        uint64_t a[40] = {0};
        uint64_t m = 0x02200000;                     /* guest word = PTHREAD_MUTEX_INITIALIZER (0) */
        memset(guest + m, 0, 8);
        a[5] = m;
        int ok = hle_dispatch("scePthreadMutexLock", a) == 0;
        uint64_t h; memcpy(&h, guest + m, 8);
        ok = ok && (h >> 48) == 0x5359;              /* handle created lazily */
        ok = ok && hle_dispatch("scePthreadMutexLock", a) == 0;      /* recursive */
        ok = ok && hle_dispatch("scePthreadMutexTrylock", a) == 0;
        ok = ok && hle_dispatch("scePthreadMutexUnlock", a) == 0;
        ok = ok && hle_dispatch("scePthreadMutexUnlock", a) == 0;
        ok = ok && hle_dispatch("scePthreadMutexUnlock", a) == 0;
        ok = ok && hle_dispatch("scePthreadMutexUnlock", a) != 0;    /* not owned any more */
        uint64_t c = 0x02200010;
        memset(guest + c, 0, 8);
        uint64_t b[40] = {0};
        b[5] = c; b[4] = m; b[3] = 10;
        hle_dispatch("scePthreadMutexLock", a);
        ok = ok && hle_dispatch("scePthreadCondTimedwait", b) == 0x8002003cull;   /* nobody signals */
        ok = ok && hle_dispatch("scePthreadMutexUnlock", a) == 0;    /* re-acquired after the wait */
        printf("%-22s %s\n", "mutex/cond", ok ? "PASS" : "FAIL");
        fails += !ok;
    }
    /* C++ static guards (P-D36): construct once */
    {
        uint64_t a[40] = {0};
        uint64_t g = 0x02200100;
        memset(guest + g, 0, 8);
        a[5] = g;
        int ok = hle_dispatch("__cxa_guard_acquire", a) == 1;   /* first: build it */
        hle_dispatch("__cxa_guard_release", a);
        ok = ok && hle_dispatch("__cxa_guard_acquire", a) == 0; /* then: already built */
        ok = ok && guest[g] == 1;
        printf("%-22s %s\n", "cxa_guard", ok ? "PASS" : "FAIL");
        fails += !ok;
    }
    /* realloc regression (P-D35): realloc(NULL, n) and growing reallocs returned NULL */
    {
        uint64_t a[40] = {0};
        a[5] = 0; a[4] = 24;
        uint64_t p = hle_dispatch("realloc", a);
        int ok1 = p != 0;
        if (p) memcpy(guest + p, "0123456789abcdefghijklm", 24);
        a[5] = p; a[4] = 4096;
        uint64_t q = hle_dispatch("realloc", a);
        int ok2 = q != 0 && memcmp(guest + q, "0123456789abcdefghijklm", 24) == 0;
        printf("%-22s %s\n", "realloc(NULL,n)", ok1 ? "PASS" : "FAIL"); fails += !ok1;
        printf("%-22s %s\n", "realloc grow+copy", ok2 ? "PASS" : "FAIL"); fails += !ok2;
        a[5] = 0x1234; a[4] = 0;
        hle_dispatch("free", a);   /* foreign pointer: must be ignored, not crash */
        printf("%-22s %s\n", "free(foreign)", "PASS");
    }
    printf("RESULT: %s\n", fails ? "FAIL" : "PASS");
    return fails ? 1 : 0;
}
