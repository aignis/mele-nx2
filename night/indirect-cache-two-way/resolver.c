
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
extern uint64_t pack(uint64_t,uint64_t,uint64_t),resolve(uint64_t,uint64_t),peek(uint64_t,uint64_t);
int main(int argc,char **argv){
 assert(argc==2);FILE *f=fopen(argv[1],"rb");assert(f);uint64_t row[2];unsigned n=0;
 const uint64_t bases[]={0x100000000ULL,0x200000000ULL,0x123450000000ULL,0x7fff00000000ULL};
 while(fread(row,16,1,f)==1){for(unsigned i=0;i<4;i++){uint64_t b=bases[i];pack(row[0],b+row[1],b);assert(resolve(row[0],b)==b+row[1]);assert(resolve(row[0]+0x100000000ULL,b)==0);assert(resolve(row[0]^0x8000000000000000ULL,b)==0);}n++;}assert(n==75320);fclose(f);
 const uint64_t keys[]={0,1,4095,0xffffffffULL};
 for(unsigned k=0;k<4;k++)for(unsigned i=0;i<4;i++){uint64_t b=bases[i];pack(keys[k],b+0xfffffffcULL,b);assert(resolve(keys[k],b)==b+0xfffffffcULL);assert(!pack(keys[k],b,b));assert(!pack(keys[k],b+0x100000000ULL,b));assert(!pack(keys[k],b-4,b));assert(!pack(keys[k],b+1,b));assert(!pack(keys[k]+0x100000000ULL,b+4,b));}
 uint64_t b=bases[2];pack(32,b+0x1000,b);pack(4129,b+0x2000,b);
 assert(resolve(32,b)==b+0x1000 && resolve(4129,b)==b+0x2000);
 uint64_t before=peek(32,1);assert(!pack(4129,b+0x2000,b));assert(peek(32,1)==before);
 pack(2080,b+0x3000,b);assert(resolve(32,b)==0 && resolve(4129,b)==b+0x2000 && resolve(2080,b)==b+0x3000);
 puts("SOA_ASM_RESOLVER_PASS rows75320 bases4 ranges64 aliases collisions secondary duplicate-no-demotion replacement");
}
