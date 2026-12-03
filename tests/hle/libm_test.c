/* Host test: runtime/bare/libm_shims.c against the system libm (P-D36).
 *   clang -std=c11 -O1 tests/hle/libm_test.c runtime/bare/libm_shims.c -o out/libm_test.exe */
#include <math.h>
#include <stdint.h>
#include "../../runtime/bare/hle_call.h"
#include <stdio.h>
#include <string.h>

uint8_t guest[1 << 20];

static int fails, checks;
static double call1(const char *n, double x, double y) {
    uint64_t a[40] = {0}, ret;
    LiftHleResult result={0};
    memcpy(&a[22], &x, 8);
    memcpy(&a[24], &y, 8);
    result.fp_set = 0;
    me1_math_dispatch_frame(n, a, &ret, sizeof guest, &result);
    double r;
    memcpy(&r, &result.fp_bits, 8);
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
#ifdef T2592_EQUIVALENCE
#include "../../runtime/switch/source/lift_hle_route.h"
extern int reference_math_dispatch_frame(const char *,const uint64_t *,uint64_t *,uint64_t,LiftHleResult *);
static void exact_equivalence(void) {
    static const struct {const char *name;unsigned operation;} ops[]={
#include "math-operations.inc"
    };
    static const uint64_t edge[]={0,0x8000000000000000ull,1,0x000fffffffffffffull,
      0x3fe0000000000000ull,0xbfe0000000000000ull,0x4008000000000000ull,
      0x7ff0000000000000ull,0xfff0000000000000ull,0x7ff8000000001234ull,
      0x7ff0000000001234ull,0x7fefffffffffffffull,0x3f000000,0xbf800000,
      0x7f800000,0x7fc01234};
    unsigned char before[1024], after[1024];
    const uint64_t ptrs[]={0,128,1020,1024};
    for(unsigned n=0;n<sizeof ops/sizeof ops[0];n++) {
      checks++; if(me1_math_resolve(ops[n].name)!=ops[n].operation) fails++;
      for(unsigned e=0;e<sizeof edge/sizeof edge[0];e++) for(unsigned p=0;p<4;p++) {
        uint64_t a[40]={0},saved[40];a[22]=edge[e];a[24]=edge[(e+3)%16];
        a[5]=ptrs[p];a[4]=ptrs[(p+1)%4];memcpy(saved,a,sizeof a);
        memset(guest,0xa5,1024);memcpy(guest+128," -12.5e2xyz",11);
        if(!strcmp(ops[n].name,"wcstod")){uint16_t w[]={32,45,49,50,46,53,101,50,120,0};memcpy(guest+128,w,sizeof w);}
        if(e&1) memset(guest+128,0,20); /* no digits, including wide */
        memcpy(before,guest,1024);
        uint64_t rx=~0ull,ry=rx;LiftHleResult x={11,12,13},y=x;
        int hx=reference_math_dispatch_frame(ops[n].name,a,&rx,1024,&x);
        memcpy(after,guest,1024);memcpy(guest,before,1024);
        int hy=me1_math_dispatch_op(ops[n].operation,a,&ry,1024,&y);
        checks++;if(hx!=hy || rx!=ry || memcmp(&x,&y,sizeof x) || memcmp(after,guest,1024) || memcmp(saved,a,sizeof a)) {
          printf("EXACT_FAIL %s edge=%u pointer=%u\n",ops[n].name,e,p);fails++;
        }
        memcpy(guest,before,1024);ry=~0ull;y=(LiftHleResult){11,12,13};
        hy=me1_math_dispatch_frame(ops[n].name,a,&ry,1024,&y);
        checks++;if(hx!=hy || rx!=ry || memcmp(&x,&y,sizeof x) || memcmp(after,guest,1024)) fails++;
      }
    }
    uint64_t a[40]={0},r=9;LiftHleResult x={1,2,3},saved=x;
    checks++;if(me1_math_resolve(NULL) || me1_math_resolve("sqrt-extra") || me1_math_resolve("strlen") ||
      me1_math_dispatch_op(0,a,&r,1024,&x) || r || memcmp(&x,&saved,sizeof x)) fails++;
    printf("EXACT operations=57 cases=%u comparisons=%u\n",57*16*4,57*16*4*2);
}
#endif
int main(void) {
    LiftHleResult result={0};
#ifdef T2592_EQUIVALENCE
    exact_equivalence();
#endif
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
    LiftHleResult result={0};
        float f = 0.5f, out;
        memcpy(&a[22], &f, 4);
        me1_math_dispatch_frame("sinf", a, &ret, sizeof guest, &result);
        memcpy(&out, &result.fp_bits, 4);
        checks++;
        if (fabsf(out - sinf(0.5f)) > 1e-7f) { printf("FAIL sinf got %g\n", out); fails++; }
    }
    /* strtod on a guest string */
    {
        const char *s = "  -12.5e2xyz";
        memcpy(guest + 100, s, strlen(s) + 1);
        uint64_t a[40] = {0}, ret;
    LiftHleResult result={0};
        a[5] = 100; a[4] = 200;
        me1_math_dispatch_frame("strtod", a, &ret, sizeof guest, &result);
        double r; memcpy(&r, &result.fp_bits, 8);
        uint64_t end; memcpy(&end, guest + 200, 8);
        checks++;
        if (r != -1250.0 || end != 100 + 9) { printf("FAIL strtod got %g end %llu\n", r, (unsigned long long)end); fails++; }
    }
    printf("%d checks, %d failures\nRESULT: %s\n", checks, fails, fails ? "FAIL" : "PASS");
    return fails != 0;
}
