#include "machine.h"


#include <assert.h>
#include <stdio.h>
#include <setjmp.h>
struct Arena { uint8_t*p;Arena(size_t n):p((uint8_t*)calloc(n,1)){assert(p);}~Arena(){free(p);}uint8_t*data(){return p;}size_t size(){return 0x2800000;}uint8_t&operator[](size_t i){return p[i];} };
static jmp_buf failure;
static uint64_t failed_pc;
[[noreturn]] void fail(uint64_t pc){failed_pc=pc;longjmp(failure,1);}
static void put(Arena&m,size_t p,uint64_t v){memcpy(m.data()+p,&v,8);}
static uint64_t get(Arena&m,size_t p){uint64_t v;memcpy(&v,m.data()+p,8);return v;}
static uint8_t seen[0x3000000];
static unsigned unique_pcs;
static unsigned callbacks;
static bool run(GuestContext&c,unsigned quota){
 while(c.rip!=0x1234cafe){
  if(!quota--)return false;
  assert(c.rip<sizeof seen);if(!seen[c.rip]){seen[c.rip]=1;unique_pcs++;}
  if(c.rip==0x300000){ // Explicit test-only external C++ callback.
   callbacks++;c.rax=1;memcpy(&c.rip,c.mem_base+c.rsp,8);c.rsp+=8;
  }else tree_step(&c);
 }
 return true;
}
int main(){
 unsigned cases=0;
 for(unsigned mode=0;mode<2;mode++)for(unsigned variant=0;variant<8;variant++)for(unsigned flags=0;flags<64;flags++){
  Arena m(0x2800000);GuestContext c{};c.mem_base=m.data();c.mem_size=m.size();
  c.rip=0x1753e10;c.rsp=0x20000;c.rdi=0x10000;c.rbx=0xabcdef;c.rbp=0x987654;
  c.cf=flags&1;c.zf=(flags>>1)&1;c.sf=(flags>>2)&1;c.of=(flags>>3)&1;c.pf=(flags>>4)&1;c.af=flags>>5;
  put(m,0x20000,0x1234cafe);put(m,0x10000,0x13000);put(m,0x10010,1);put(m,0x10018,0x11000);put(m,0x13010,0x300000);
  put(m,0x11000,(variant==1||variant==2||variant==5||variant==6)?3:UINT32_MAX);
  put(m,0x275a880,0x15000);put(m,0x15080,0x16000);put(m,0x15088,3);m[0x269de28]=mode;
  for(unsigned n=0;n<3;n++){
   unsigned node=0x17000+n*0x1000,array=0x1a000+n*0x100;
   put(m,0x16000+8*n,node);put(m,node+0x68,array);put(m,node+0x70,4);
   put(m,node+0x1a4,(variant==2||variant==6)?4:0);
   put(m,node+0x328,(variant==5&&n<2)||(variant==6&&n==0)?1:0);
   for(unsigned j=0;j<4;j++){unsigned item=0x30000+n*0x2000+j*0x400;
    put(m,array+8*j,(variant==3||variant==7)?0:item);put(m,item+0x27c,(variant==4&&j<2)||variant==7?1:0);
   }
  }
  // Independent expected list search, including node transitions and mode-specific skips.
  uint64_t expected=0;
  int initial=(int)(uint32_t)get(m,0x11000);
  for(unsigned n=0;n<3&&!expected;n++){
   if(!mode&&((variant==5&&n<2)||(variant==6&&n==0)))continue;
   int start=n==0?initial+1:((variant==2||variant==6)?4:0);
   for(int j=start;j<4;j++){
    if(variant==3||variant==7||(variant==4&&j<2))continue;
    expected=0x30000+n*0x2000+j*0x400;break;
   }
  }
  unsigned before=callbacks;assert(run(c,2000));
  assert(c.rsp==0x20008&&c.rbx==0xabcdef&&c.rbp==0x987654);
  if(get(m,0x11010)!=expected){fprintf(stderr,"list mismatch mode=%u variant=%u flags=%u got=%llx expected=%llx state=%llx\n",mode,variant,flags,(unsigned long long)get(m,0x11010),(unsigned long long)expected,(unsigned long long)get(m,0x11000));return 1;}assert(callbacks-before==(expected?1u:0u));cases++;
 }
 for(unsigned busy=0;busy<2;busy++)for(unsigned flags=0;flags<64;flags++){
  Arena m(0x2800000);GuestContext c{};c.mem_base=m.data();c.mem_size=m.size();
  c.rip=0x1753e10;c.rsp=0x20000;c.rdi=0x10000;c.rbx=0xabcdef;c.rbp=0x987654;
  c.cf=flags&1;c.zf=(flags>>1)&1;c.sf=(flags>>2)&1;c.of=(flags>>3)&1;c.pf=(flags>>4)&1;c.af=flags>>5;
  put(m,0x20000,0x1234cafe);put(m,0x10000,0x13000);put(m,0x13010,0x300000);
  put(m,0x10010,busy);put(m,0x10018,0x11000);put(m,0x11008,1);put(m,0x11010,0xface);
  unsigned before=callbacks;assert(run(c,2000));
  assert(c.rsp==0x20008&&c.rbx==0xabcdef&&c.rbp==0x987654);
  assert(get(m,0x11010)==(busy?0:0xface));assert(callbacks-before==(busy?0u:1u));cases++;
 }
 GuestContext c{};c.rip=0xdeadbeef;
 if(!setjmp(failure)){tree_step(&c);assert(false);}assert(failed_pc==0xdeadbeef);
 c.rip=0x1753e10;assert(!run(c,0));
 printf("PASS cases=%u callbacks=%u unique_pcs=%u parent_child_tree C++_only missing quota stack callee_saved list_result\n",cases,callbacks,unique_pcs);
}
