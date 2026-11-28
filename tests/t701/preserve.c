#include <assert.h>
#include <stdint.h>
#include <stdio.h>
void lift_fixed720_probe(uint64_t id,const uint64_t *f){assert(id==42&&f[0]==123&&f[1]==11&&f[19]==19);__asm__ volatile("mov x1,#0; movi v0.16b,#0; movi v31.16b,#0; cmp x1,#1":::"x1","v0","v31","cc");}
extern int test_preserve(void);
int main(void){assert(!test_preserve());puts("PASS real AArch64 probe frame, GPR, SIMD and NZCV preservation");}
