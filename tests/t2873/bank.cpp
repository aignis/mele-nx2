#include "machine.h"
#include <vector>
#include <set>
#include <cassert>
#include <cstdio>
static void put(std::vector<uint8_t>&m,size_t p,uint64_t v){memcpy(m.data()+p,&v,8);}
static uint64_t get(std::vector<uint8_t>&m,size_t p){uint64_t v;memcpy(&v,m.data()+p,8);return v;}
static std::set<uint64_t> seen;
static unsigned callbacks;
static void run(GuestContext&c,unsigned quota){
 while(c.rip!=0x1234cafe){
  if(!quota--)throw std::runtime_error("quota exhausted");
  seen.insert(c.rip);
  if(c.rip==0x300000){ // Explicit test-only external C++ callback.
   callbacks++;c.rax=1;memcpy(&c.rip,c.mem_base+c.rsp,8);c.rsp+=8;
  }else tree_step(&c);
 }
}
int main(){
 unsigned cases=0;
 for(unsigned mode=0;mode<2;mode++)for(unsigned variant=0;variant<8;variant++)for(unsigned flags=0;flags<64;flags++){
  std::vector<uint8_t> m(0x2800000);GuestContext c{};c.mem_base=m.data();c.mem_size=m.size();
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
  uint64_t expected=0;int index=(int)(uint32_t)get(m,0x11000);unsigned node=0;
  while(node<3){
   if(!mode&&((variant==5&&node<2)||(variant==6&&node==0))){node++;index=(variant==2||variant==6)?4:0;}else index++;
   while(node<3&&index>=4){node++;index=(variant==2||variant==6)?4:0;}
   if(node>=3)break;
   if(variant==3||variant==7)continue;
   if(variant==4&&index<2)continue;
   expected=0x30000+node*0x2000+index*0x400;break;
  }
  unsigned before=callbacks;run(c,2000);
  assert(c.rsp==0x20008&&c.rbx==0xabcdef&&c.rbp==0x987654);
  assert(get(m,0x11010)==expected);assert(callbacks-before==(expected?1u:0u));cases++;
 }
 GuestContext c{};c.rip=0xdeadbeef;bool missing=false;try{tree_step(&c);}catch(Missing e){missing=e.pc==0xdeadbeef;}assert(missing);
 c.rip=0x1753e10;bool quota=false;try{run(c,0);}catch(const std::runtime_error&){quota=true;}assert(quota);
 printf("PASS cases=%u callbacks=%u unique_pcs=%zu parent_child_tree C++_only missing quota stack callee_saved list_result\n",cases,callbacks,seen.size());
}
