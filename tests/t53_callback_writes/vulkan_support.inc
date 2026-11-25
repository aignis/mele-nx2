#include "lift_sync.h"
extern "C" {
#include "cases.h"
uint64_t __real_lift_vc_memory_write_acquire(uint64_t,uint64_t);
void __real_lift_vc_memory_write_release(uint64_t);
}
static T53Case current;
static thread_local bool callback_writer,write_token,primary_token;
static std::atomic<bool> callback_ready{},allow_finish{};
static unsigned acquired,released;
static bool claim_case(){return std::string_view(current.id)=="once-claim";}
static bool finish_case(){return !current.sort&&!claim_case();}
extern "C" int t53_token_live(void){return write_token;}
extern "C" uint64_t __wrap_lift_vc_memory_write_acquire(uint64_t address,uint64_t bytes){
 if(callback_writer)check(!write_token&&!lift_sync_depth,"nested writer lease or service lock");
 primary_token=callback_writer&&address>=current.address&&address-current.address<current.bytes;
 if(primary_token){check(bytes<=current.bytes-(address-current.address),"reservation exceeds operation");++acquired;if(state.entered.load(std::memory_order_acquire))state.attempted.store(true,std::memory_order_release);}
 auto token=__real_lift_vc_memory_write_acquire(address,bytes);if(callback_writer)write_token=true;return token;
}
extern "C" void __wrap_lift_vc_memory_write_release(uint64_t token){
 if(callback_writer){check(write_token&&!lift_sync_depth,"writer release with service lock");if(primary_token)++released;}
 __real_lift_vc_memory_write_release(token);if(callback_writer)write_token=false;
}
extern "C" void t53_callback_gate(){
 check(!write_token&&!lift_sync_depth,"reservation or lock retained in callback");callback_ready.store(true,std::memory_order_release);
 if(claim_case()){if(state.mode!="fixed")state.attempted.store(true,std::memory_order_release);await([]{return allow_finish.load(std::memory_order_acquire);},"claim snapshot not taken");}
 else await([]{return state.entered.load(std::memory_order_acquire);},"completion readback did not enter");
}
static uint8_t* callback_alias(const T40Backing& backing,uint64_t bytes){
 void*a=mmap(nullptr,0xe0000000ULL,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);check(a!=MAP_FAILED,"reserve guest arena");auto*base=static_cast<uint8_t*>(a);
 check(mmap(base+state.begin,bytes,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,backing.fd,backing.offset)==base+state.begin,"map actual backing alias");
 check(mmap(base+0x20000,0x80000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==base+0x20000,"map callback scratch");return base;
}
