#include <stdint.h>
#include <stdio.h>
int main(void){
uint64_t vals[]={0,1,0x7fffffff,0x80000000,0xffffffff,0x100000000,0x8000000000000000ULL,~0ULL};
for(unsigned i=0;i<8;i++){uint64_t x=vals[i],f;__asm__ volatile("shrq $32,%0; pushfq; popq %1":"+r"(x),"=r"(f)::"cc");
unsigned parity=__builtin_parity((unsigned char)x)==0;
if(x!=(vals[i]>>32)||((f>>0)&1)!=((vals[i]>>31)&1)||((f>>6)&1)!=(x==0)||((f>>7)&1)!=(x>>63)||((f>>2)&1)!=parity)return 1;
}
puts("PASS native x86 SHR64 count32: eight boundary values, result/CF/ZF/SF/PF; OF/AF undefined excluded");return 0;
}
