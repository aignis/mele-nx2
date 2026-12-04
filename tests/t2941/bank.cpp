#include "machine.h"
#include <assert.h>
#include <stdio.h>
extern void constructor_step(GuestContext*);
static uint64_t active_pc;static unsigned object_stores;
[[noreturn]] void fail(uint64_t pc){fprintf(stderr,"FIRST_DISAGREEMENT active_pc=%llx address_or_target=%llx\n",(unsigned long long)active_pc,(unsigned long long)pc);exit(2);}
static void require(bool ok,uint64_t address){if(!ok)fail(address);}
void t2941_write(uint64_t address,const void*value,size_t size){
 if(address>=0x2645c80&&address<0x2645c90){uint64_t v=0;memcpy(&v,value,size);printf("OBJECT_WRITE pc=%llx address=%llx width=%zu value=%llx\n",(unsigned long long)active_pc,(unsigned long long)address,size,(unsigned long long)v);object_stores++;}
}
static uint64_t read64(uint8_t*m,uint64_t a){uint64_t v;memcpy(&v,m+a,8);return v;}
int main(int argc,char**argv){
 setbuf(stdout,nullptr);require(argc==3,0);const size_t size=0x3000000;auto m=(uint8_t*)calloc(1,size);require(m!=nullptr,0);
 FILE*f=fopen(argv[1],"rb");require(f!=nullptr,0);size_t n=fread(m,1,size,f);fclose(f);require(n>0x2645558,0);
 f=fopen(argv[2],"rb");require(f!=nullptr,0);uint64_t r[2];unsigned applied=0;while(fread(r,sizeof r,1,f)==1){require(r[0]+8<=size,r[0]);memcpy(m+r[0],r+1,8);applied++;}fclose(f);
 require(read64(m,0x259aaf0)==0x2645558,0x259aaf0);require(read64(m,0x2645538)==0x24af0,0x2645538);
 // External __stack_chk_guard object binding is an explicit valid fixture.
 uint64_t guard=0x2f01000,stamp=0x1234fedc5678ba90ULL;memcpy(m+0x259ab00,&guard,8);memcpy(m+guard,&stamp,8);
 uint8_t before[16];memcpy(before,m+0x2645c80,16);
 GuestContext c{};c.mem_base=m;c.mem_size=size;c.rip=0x20;c.rsp=0x2faffc8;c.rbp=0x2fafff8;c.rbx=0x2f00040;c.r14=1;c.r15=0x2f00008;
 uint64_t resume=0xb2;memcpy(m+c.rsp,&resume,8);unsigned steps=0;bool table=false,call=false;
 printf("RELOCATIONS applied=%u table=2645538 target=%llx list_end=%llx guard_fixture=%llx\n",applied,(unsigned long long)read64(m,0x2645538),(unsigned long long)read64(m,0x259aaf0),(unsigned long long)guard);
 while(c.rip!=0x1cf49a0){require(steps++<128,c.rip);active_pc=c.rip;
  printf("STEP pc=%llx rsp=%llx rbp=%llx rax=%llx rdi=%llx\n",(unsigned long long)c.rip,(unsigned long long)c.rsp,(unsigned long long)c.rbp,(unsigned long long)c.rax,(unsigned long long)c.rdi);
  if(active_pc==0x64){require(c.rbx==0x2645538,c.rbx);table=true;}
  constructor_step(&c);
  if(active_pc==0x64){require(c.rax==0x24af0,c.rax);printf("TABLE_READ address=2645538 value=%llx\n",(unsigned long long)c.rax);}
  if(active_pc==0x72){require(c.rip==0x24af0&&read64(m,c.rsp)==0x74,c.rip);call=true;puts("INDIRECT_CALL from=72 to=24af0 stacked=74");}
 }
 active_pc=c.rip;require(table&&call,c.rip);require(c.rdi==c.rbp-0x58,c.rdi);require(read64(m,c.rsp)==0x2ca80,c.rsp);require(object_stores==3,object_stores);
 require(read64(m,0x2645c80)==0,0x2645c80);uint32_t tail;memcpy(&tail,m+0x2645c88,4);require(tail==0,0x2645c88);require(!memcmp(m+0x2645c8c,before+12,4),0x2645c8c);require(read64(m,guard)==stamp,guard);
 printf("PASS stop=1cf49a0 rdi=%llx rbp_minus_58=%llx stacked=2ca80 steps=%u object_stores=3 object_bytes_zero=12 guard=unchanged handler_executed=0\n",(unsigned long long)c.rdi,(unsigned long long)(c.rbp-0x58),steps);
 free(m);
}
