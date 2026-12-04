// SPDX-License-Identifier: GPL-2.0-or-later
#include "machine.h"
#define _Static_assert static_assert
#define xmm_reg_t LiftXmm
#include "guest_context.h"
#undef xmm_reg_t
#include <assert.h>
#include <stdio.h>
struct Arena { uint8_t*p;Arena(size_t n):p((uint8_t*)calloc(n,1)){assert(p);}~Arena(){free(p);}uint8_t*data(){return p;}size_t size(){return 0x2800000;}uint8_t&operator[](size_t i){return p[i];} };
static void put(Arena&m,size_t p,uint64_t v){memcpy(m.data()+p,&v,8);}
[[noreturn]] void fail(uint64_t pc){fprintf(stderr,"unresolved %llx\n",(unsigned long long)pc);abort();}
extern "C" {
LiftGuestContext reference_state;
thread_local LiftGuestContext*lift_host_active_context_v2=&reference_state;
thread_local LiftGuestContext lift_host_main_context_v2;
void reference_run(LiftGuestContext*,uint8_t*);
}
static GuestContext cpp_child;
static LiftGuestContext native_child;
static unsigned child_events,cpp_events;
static uint8_t *native_mem,*native_child_mem,*cpp_child_mem;
extern "C" void reference_snapshot(unsigned child){
 auto&c=reference_state;uint64_t f=c.arm_nzcv;
 c.cf=1-((f>>29)&1);c.zf=(f>>30)&1;c.sf=f>>31;c.of=(f>>28)&1;
 if(child) {child_events++;native_child=c;memcpy(native_child_mem,native_mem,0x2800000);}
}
#define GPRS(X) X(rax) X(rcx) X(rdx) X(rbx) X(rsp) X(rbp) X(rsi) X(rdi) X(r8) X(r9) X(r10) X(r11) X(r12) X(r13) X(r14) X(r15) X(rip) X(fs_base) X(gs_base)
#define FLAGS(X) X(cf) X(zf) X(sf) X(of) X(pf) X(af) X(df)
#define FIELDS(X) GPRS(X) FLAGS(X)
static void init_native(GuestContext&c){
 memset(&reference_state,0,sizeof reference_state);
 #define COPY(n) reference_state.n=c.n;
 FIELDS(COPY)
 #undef COPY
 reference_state.arm_nzcv=(uint64_t(c.sf)<<31)|(uint64_t(c.zf)<<30)|(uint64_t(!c.cf)<<29)|(uint64_t(c.of)<<28);
}
static uint8_t*initial_mem;
static unsigned differences;
static void compare(const char*point,GuestContext&c,LiftGuestContext&r,uint8_t*cm,uint8_t*rm,bool af_defined){
 printf("{\"point\":\"%s\",\"fields\":{",point);bool first=true;
 #define CHECK(n) {if(!first)printf(",");first=false;printf("\"" #n "\":[%llu,%llu]",(unsigned long long)r.n,(unsigned long long)c.n);if(r.n!=c.n){differences++;fprintf(stderr,"DIVERGENCE %s " #n " ARM=%llx CPP=%llx\n",point,(unsigned long long)r.n,(unsigned long long)c.n);}}
 GPRS(CHECK) CHECK(cf) CHECK(zf) CHECK(sf) CHECK(of) CHECK(pf) CHECK(df)
 if(af_defined){CHECK(af)}
 #undef CHECK
 printf("},\"af_defined\":%s",af_defined?"true":"false");
 size_t count=0,first_byte=0;for(size_t i=0;i<0x2800000;i++)if(cm[i]!=rm[i]){if(!count)first_byte=i;count++;}
 printf(",\"memory_differences\":%zu,\"first_memory_byte\":%zu}\n",count,first_byte);
 printf("{\"writes_at_checkpoint\":\"%s\",\"bytes\":[",point);bool first_write=true;
 for(size_t i=0;i<0x2800000;i++)if(cm[i]!=initial_mem[i]||rm[i]!=initial_mem[i]){if(!first_write)printf(",");first_write=false;printf("[%zu,%u,%u,%u]",i,initial_mem[i],rm[i],cm[i]);}printf("]}\n");
 if(count){differences++;fprintf(stderr,"DIVERGENCE %s memory first=%zx ARM=%02x CPP=%02x count=%zu\n",point,first_byte,rm[first_byte],cm[first_byte],count);}
}
int main(){
 #define OFFSET(n) static_assert(offsetof(GuestContext,n)==offsetof(LiftGuestContext,n),#n);
 FIELDS(OFFSET)
 #undef OFFSET
 printf("{\"abi\":{\"GuestContext_size\":%zu,\"LiftGuestContext_size\":%zu,\"historical_mem_base\":%zu,\"accepted_arm_nzcv\":%zu}}\n",sizeof(GuestContext),sizeof(LiftGuestContext),offsetof(GuestContext,mem_base),offsetof(LiftGuestContext,arm_nzcv));

 #define ABI(n) printf("{\"abi_field\":\"" #n "\",\"historical_offset\":%zu,\"accepted_offset\":%zu,\"historical_bytes\":%zu,\"accepted_bytes\":%zu}\n",offsetof(GuestContext,n),offsetof(LiftGuestContext,n),sizeof(((GuestContext*)0)->n),sizeof(((LiftGuestContext*)0)->n));
 FIELDS(ABI) ABI(xmm) ABI(ymmh) ABI(fpu_stack) ABI(fpu_top) ABI(fpu_cw) ABI(fpu_sw) ABI(mxcsr) ABI(mmx)
 #undef ABI
 Arena ref(0x2800000),nm(0x2800000),cm(0x2800000);native_mem=ref.data();native_child_mem=nm.data();cpp_child_mem=cm.data();
 Arena initial(0x2800000);initial_mem=initial.data();
 unsigned cases=0;
 for(unsigned mode=0;mode<2;mode++)for(unsigned variant=0;variant<8;variant++)for(unsigned flags=0;flags<64;flags++){
 #include "fixture.inc"
 memcpy(initial_mem,m.data(),m.size());memcpy(native_mem,m.data(),m.size());init_native(c);child_events=cpp_events=0;
 for(unsigned quota=2000;c.rip!=0x1234cafe;){assert(quota--);
  if(c.rip==0x1753e3d){cpp_events++;cpp_child=c;memcpy(cpp_child_mem,m.data(),m.size());}
  if(c.rip==0x300000){c.rax=1;memcpy(&c.rip,c.mem_base+c.rsp,8);c.rsp+=8;}else tree_step(&c);
 }
 reference_run(&reference_state,native_mem);
 printf("{\"case\":%u,\"mode\":%u,\"variant\":%u,\"input_flags\":%u,\"child_events\":[%u,%u]}\n",cases,mode,variant,flags,child_events,cpp_events);
 assert(child_events==cpp_events);
 // The child's final TEST/XOR leaves AF undefined in this tree; its other flags are defined.
 if(cpp_events)compare("child_return",cpp_child,native_child,cpp_child_mem,native_child_mem,false);
 // Parent ADD RSP,8 defines all arithmetic flags; POP/RET preserve them.
 compare("parent_return",c,reference_state,m.data(),native_mem,true);
 if(differences){printf("{\"result\":\"DIVERGENCE\",\"case\":%u,\"differences\":%u}\n",cases,differences);return 2;}cases++;
 }
 printf("{\"result\":\"EQUIVALENT\",\"cases\":%u}\n",cases);
}
