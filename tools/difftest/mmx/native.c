#include <stdint.h>
#include <stdio.h>
uint64_t a[]={0xffff80007fff0001ULL,0x8000ffff0001ffffULL,0xffff0000ffff0000ULL,0x123480007fffabcdULL},b[]={0xffff80008000ffffULL,0x7fff8000ffff0002ULL,0xffff0000ffff0000ULL,0xfedc7fff80001234ULL};
#define OP(ins) if(m==0) __asm__ volatile("movq %1,%%mm0; movq %2,%%mm1; " ins " %%mm1,%%mm0; movq %%mm0,%0; emms":"=r"(z):"r"(x),"r"(y):"mm0","mm1"); else if(m==1) __asm__ volatile("movq %1,%%mm0; " ins " %2,%%mm0; movq %%mm0,%0; emms":"=r"(z):"r"(x),"m"(y):"mm0"); else __asm__ volatile("movq %1,%%mm0; " ins " %%mm0,%%mm0; movq %%mm0,%0; emms":"=r"(z):"r"(x):"mm0");
int main(){for(int s=0;s<2;s++)for(int m=0;m<3;m++)for(int i=0;i<4;i++){uint64_t x=a[i],y=b[i],z;if(s){OP("pmulhw")}else{OP("pmulhuw")}printf("%d %d %d %016llx\n",s,m,i,(unsigned long long)z);}}
