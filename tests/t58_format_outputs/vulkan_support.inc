#include "lift_sync.h"
extern "C" {
#include "api.h"
uint64_t __real_lift_vc_memory_write_acquire(uint64_t,uint64_t);
void __real_lift_vc_memory_write_release(uint64_t);
}
static T58Case current;
static thread_local bool math_writer,write_token,synthetic_token;
static std::atomic<bool> output_ready{},selected_done{};
static unsigned acquired,released,selected;
extern "C" void t58_format_waiting(void){}
extern "C" int t58_token_live(void){return write_token;}
extern "C" uint64_t __wrap_lift_vc_memory_write_acquire(uint64_t address,uint64_t bytes){
 if(math_writer){check(!write_token&&!lift_sync_depth,"format lease under lock or nested lease");check(t58_try_format_lock(),"format mutex held while acquiring");
  check(acquired<current.count,"unexpected lease");const auto&w=current.writes[acquired];check(address==w.address&&bytes==w.size,"lease range mismatch");++acquired;
  if(acquired==selected){output_ready.store(true,std::memory_order_release);await([]{return state.entered.load(std::memory_order_acquire);},"selected readback not reached");state.attempted.store(true,std::memory_order_release);}
  if(state.mode=="raw"&&acquired==selected){write_token=synthetic_token=true;return 0x7fffffff00000000ULL;}
 }
 auto token=__real_lift_vc_memory_write_acquire(address,bytes);if(math_writer)write_token=true;return token;
}
extern "C" void __wrap_lift_vc_memory_write_release(uint64_t token){
 if(math_writer){check(write_token&&!lift_sync_depth,"string release under lock");const auto&w=current.writes[released];check(std::memcmp(guest+w.address,current.expected+w.address-state.begin,w.size)==0,"write differs before release");++released;if(synthetic_token){check(token==0x7fffffff00000000ULL,"raw token mismatch");synthetic_token=write_token=false;selected_done.store(true,std::memory_order_release);return;}}
 __real_lift_vc_memory_write_release(token);if(math_writer)write_token=false;
}
static uint8_t* math_alias(const T40Backing& backing,uint64_t bytes){
 void*a=mmap(nullptr,0xe0000000ULL,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);check(a!=MAP_FAILED,"reserve guest arena");auto*base=static_cast<uint8_t*>(a);
 check(mmap(base+state.begin,bytes,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,backing.fd,backing.offset)==base+state.begin,"map actual backing alias");
 check(mmap(base+0x20000,0x40000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==base+0x20000,"map heap scratch");return base;
}
