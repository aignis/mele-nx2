#include "lift_sync.h"
#include "lift_hle_io.h"
extern "C" {
#include "cases.h"
uint64_t __real_lift_vc_memory_write_acquire(uint64_t,uint64_t);
void __real_lift_vc_memory_write_release(uint64_t);
}
static T50Case current;
static thread_local bool io_writer;
static unsigned acquired,released;
extern "C" uint64_t __wrap_lift_vc_memory_write_acquire(uint64_t address,uint64_t bytes){
 if(io_writer){check(!lift_sync_depth,"lease acquired under IO4");check(address==current.address&&bytes==current.size,"output lease interval mismatch");++acquired;state.attempted.store(true,std::memory_order_release);}
 return __real_lift_vc_memory_write_acquire(address,bytes);
}
extern "C" void __wrap_lift_vc_memory_write_release(uint64_t token){
 if(io_writer){check(!lift_sync_depth,"lease released under IO4");++released;}
 __real_lift_vc_memory_write_release(token);
}
static void io4_probe(){
 std::atomic<bool> done{};std::jthread observer([&]{me1_io_set_strict(0);done.store(true,std::memory_order_release);});
 await([&]{return done.load(std::memory_order_acquire);},"IO4 retained while waiting on GPU readback");observer.join();std::fprintf(stderr,"T50_IO4_PROGRESS writer_waiting=1\n");
}
static std::array<uint8_t*,2> io_aliases(const T40Backing& backing,uint64_t bytes){
 std::array<uint8_t*,2> arenas{};
 for(auto& base:arenas){
  void*a=mmap(nullptr,0x100000000ULL,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);check(a!=MAP_FAILED,"reserve full guest arena");base=static_cast<uint8_t*>(a);
  check(mmap(base+state.begin,bytes,PROT_READ|PROT_WRITE,MAP_SHARED|MAP_FIXED,backing.fd,backing.offset)==base+state.begin,"map output aliases");
  check(mmap(base+0x20000,0x10000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0)==base+0x20000,"map input scratch");
 }
 return arenas;
}
