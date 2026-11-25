#include "lift_sync.h"
extern "C" {
#include "cases.h"
uint64_t __real_lift_vc_memory_write_acquire(uint64_t,uint64_t);
void __real_lift_vc_memory_write_release(uint64_t);
}
static T52Case current;
static thread_local bool libc_writer,write_token;
static unsigned acquired,released;
extern "C" int t52_token_live(void){return write_token;}
extern "C" uint64_t __wrap_lift_vc_memory_write_acquire(uint64_t address,uint64_t bytes){
 if(libc_writer){check(!lift_sync_depth,"lease requested with service lock");check(address==current.dst&&bytes==current.n,"lease not exact destination");++acquired;state.attempted.store(true,std::memory_order_release);}
 auto token=__real_lift_vc_memory_write_acquire(address,bytes);if(libc_writer)write_token=true;return token;
}
extern "C" void __wrap_lift_vc_memory_write_release(uint64_t token){
 if(libc_writer){check(!lift_sync_depth,"lease released with service lock");++released;}
 __real_lift_vc_memory_write_release(token);if(libc_writer)write_token=false;
}
static uint8_t* libc_alias(const T40Backing& backing,uint64_t bytes){
 void*a=mmap(nullptr,0xe0000000ULL,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);check(a!=MAP_FAILED,"reserve guest arena");auto*base=static_cast<uint8_t*>(a);
 check(mmap(base+state.begin,bytes,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,backing.fd,backing.offset)==base+state.begin,"map actual backing alias");
 check(mmap(base+0x20000,0x10000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==base+0x20000,"map libc scratch");return base;
}
