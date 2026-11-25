#include "lift_sync.h"
extern "C" {
#include "api.h"
uint64_t __real_lift_vc_memory_write_acquire(uint64_t,uint64_t);
void __real_lift_vc_memory_write_release(uint64_t);
}
static T54Case current,model;
static thread_local bool heap_writer,write_token,synthetic_token;
static std::atomic<bool> output_ready{};
static unsigned acquired,released,phase;
static bool output_case(){return std::string_view(current.id)=="posix"||std::string_view(current.id)=="stats";}
extern "C" int t54_token_live(void){return write_token;}
extern "C" uint64_t __wrap_lift_vc_memory_write_acquire(uint64_t address,uint64_t bytes){
 if(heap_writer){check(!write_token&&!lift_sync_depth,"heap lease under lock or nested lease");++phase;++acquired;
  const unsigned selected=output_case()?2:1;
  if(phase==selected){if(output_case()){output_ready.store(true,std::memory_order_release);await([]{return state.entered.load(std::memory_order_acquire);},"output readback not reached");}state.attempted.store(true,std::memory_order_release);}
  if(state.mode=="raw"&&phase==selected){write_token=synthetic_token=true;return 0x7fffffff00000000ULL;}
 }
 auto token=__real_lift_vc_memory_write_acquire(address,bytes);if(heap_writer)write_token=true;return token;
}
extern "C" void __wrap_lift_vc_memory_write_release(uint64_t token){
 if(heap_writer){check(write_token&&!lift_sync_depth,"heap lease release with lock");++released;if(synthetic_token){check(token==0x7fffffff00000000ULL,"raw token mismatch");synthetic_token=write_token=false;return;}}
 __real_lift_vc_memory_write_release(token);if(heap_writer)write_token=false;
}
static uint8_t* heap_alias(const T40Backing& backing,uint64_t bytes){
 void*a=mmap(nullptr,0xe0000000ULL,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);check(a!=MAP_FAILED,"reserve guest arena");auto*base=static_cast<uint8_t*>(a);
 check(mmap(base+state.begin,bytes,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,backing.fd,backing.offset)==base+state.begin,"map actual backing alias");
 check(mmap(base+0x20000,0x40000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==base+0x20000,"map heap scratch");return base;
}
static void rebase_model(uint8_t*bytes,size_t n,uint8_t*actual){for(size_t i=0;i<n;i+=8){uint64_t word;std::memcpy(&word,bytes+i,8);if(word>=(uintptr_t)t54_model_guest&&word-(uintptr_t)t54_model_guest<0xe0000000ULL){word=(uintptr_t)actual+word-(uintptr_t)t54_model_guest;std::memcpy(bytes+i,&word,8);}}}
