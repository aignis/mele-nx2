#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
typedef struct { uint64_t x[31],nzcv,sp; } State;
#define DECL(n) extern void n##_off(State*); extern void n##_on(State*);
DECL(core) DECL(full) DECL(consumer) DECL(partial)
static uint64_t rng=0x1860deadc0defeedULL;
static uint64_t next(void){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
struct Fixture {uint64_t before[2]; State s; uint64_t pf_af[2],after[2];};
static unsigned run(void(*off)(State*),void(*on)(State*),int negative){
 unsigned mismatches=0;uint64_t edges[]={0,1,2,0x80000000ULL,0xffffffffULL,0x100000000ULL,~0ULL,0xaaaaaaaa55555555ULL};
 for(unsigned seed=0;seed<16;seed++)for(unsigned n=0;n<4104;n++){
 struct Fixture a,b,initial;
 for(unsigned i=0;i<sizeof(a)/8;i++)((uint64_t*)&a)[i]=next();
 a.s.nzcv=(uint64_t)seed<<28;a.s.x[19]=n<8?edges[n]:next();a.s.x[2]=n<8?edges[n]:next();
 initial=a;b=a;off(&a.s);on(&b.s);
 if(memcmp(a.before,initial.before,16)||memcmp(b.before,initial.before,16)||memcmp(a.pf_af,initial.pf_af,32)||memcmp(b.pf_af,initial.pf_af,32)){puts("CANARY_FAIL");exit(2);}
 if(memcmp(&a.s,&b.s,sizeof(State))){mismatches++;if(!negative){printf("DIFF seed=%u case=%u\n",seed,n);exit(3);}}
 }
 return mismatches;
}
int main(void){unsigned a=run(core_off,core_on,0),b=run(full_off,full_on,0),c=run(consumer_off,consumer_on,1),d=run(partial_off,partial_on,1);if(!c||!d)return 4;printf("PASS cases_per_mode=65664 core=%u full=%u consumer_negative=%u partial_negative=%u all31GPR_SP_NZCV_PFAF_canaries\n",a,b,c,d);return 0;}
