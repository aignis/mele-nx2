/* Real x86 PF oracle: three independent architectural readers, no masks. */
#include <stdint.h>
#include <stdio.h>
int main(void) {
 uint64_t seed=0x78674;
 for(unsigned i=0;i<1024;i++) for(unsigned pf=0;pf<2;pf++) {
  seed^=seed<<13;seed^=seed>>7;seed^=seed<<17;
  uint64_t a=i<256?i:seed,b=~seed,flags,lahf;
  unsigned char p;
  __asm__ volatile("addq %4,%0; setp %1; pushfq; popq %2; lahf; movq %%rax,%3"
   : "+r"(a),"=qm"(p),"=r"(flags),"=r"(lahf):"r"(b):"rax","cc","memory");
  if(p!=((flags>>2)&1)||p!=((lahf>>10)&1)) return 1;
  printf("%u %u %u\n",i,pf,p);
 }
}
