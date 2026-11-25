#include "lift_sync.h"
extern "C" {
#include "cases.h"
uint64_t __real_lift_vc_memory_write_acquire(uint64_t,uint64_t);
void __real_lift_vc_memory_write_release(uint64_t);
}
static T51Case current;
static thread_local bool fios_writer,write_token;
static unsigned acquired,released;
extern "C" int t51_token_live(void){return write_token;}
extern "C" uint64_t __wrap_lift_vc_memory_write_acquire(uint64_t address,uint64_t bytes){
 if(fios_writer){check(!lift_sync_depth,"lease requested under fios_lock");check(address==current.address&&bytes==current.size,"FIOS lease does not match actual output");++acquired;state.attempted.store(true,std::memory_order_release);}
 auto token=__real_lift_vc_memory_write_acquire(address,bytes);if(fios_writer)write_token=true;return token;
}
extern "C" void __wrap_lift_vc_memory_write_release(uint64_t token){
 if(fios_writer){check(!lift_sync_depth,"lease released under fios_lock");++released;}
 __real_lift_vc_memory_write_release(token);if(fios_writer)write_token=false;
}
static void fios_lock_probe(){
 std::atomic<bool> done{};std::jthread observer([&]{check(t51_try_fios_lock(),"FIOS mutex retained during blocked write acquisition");done.store(true,std::memory_order_release);});
 await([&]{return done.load(std::memory_order_acquire);},"FIOS lock observer did not progress");observer.join();std::fprintf(stderr,"T51_FIOS_LOCK_PROGRESS writer_waiting=1\n");
}
static uint8_t* fios_alias(const T40Backing& backing,uint64_t bytes){
 void*a=mmap(nullptr,0xe0000000ULL,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);check(a!=MAP_FAILED,"reserve guest arena");auto*base=static_cast<uint8_t*>(a);
 check(mmap(base+state.begin,bytes,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,backing.fd,backing.offset)==base+state.begin,"map actual backing alias");
 check(mmap(base+0x20000,0x10000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==base+0x20000,"map FIOS scratch");return base;
}
