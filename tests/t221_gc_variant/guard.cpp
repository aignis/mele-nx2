// SPDX-License-Identifier: MIT
#include <cassert>
#include <cstring>
#include <cstdio>
#include <thread>
#include <semaphore>
#include <atomic>
#include <sys/mman.h>
#include "lift_gc_guard.h"
extern "C" {
unsigned hle_guard_hits=0;int lift_vc_active=1;
uint64_t lift_fast_memcpy(uint8_t*,uint64_t,uint64_t,uint64_t);
void* __real_memmove(void*,const void*,size_t);
void lift_vc_invalidate_memory(uint64_t,size_t){}
}
std::binary_semaphore half{0},resume{0},begun{0},finished{0};
thread_local bool writing;
extern "C" void* __wrap_memmove(void*d,const void*s,size_t n){
 if(!writing)return __real_memmove(d,s,n);
 __real_memmove(d,s,n/2);half.release();resume.acquire();
 __real_memmove((char*)d+n/2,(const char*)s+n/2,n-n/2);return d;
}
int main(){
 constexpr uint64_t size=0xe0000000ULL,src=0x40001000ULL,dst=0x40002000ULL;
 auto*g=(unsigned char*)mmap(nullptr,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(g!=MAP_FAILED);
 memset(g+src,0x5a,128);memset(g+dst,0,128);
 lift_gc_producer_enter();lift_gc_mapping_change(0x40000000,0x10000,1);auto first=lift_gc_mapping_generation(dst,128);assert(first);lift_gc_producer_leave();
 std::thread writer([=]{writing=true;assert(lift_fast_memcpy(g,dst,src,128)==dst);});half.acquire();
 assert(!lift_gc_collect_begin(1000000)); // cannot admit between the64-byte halves
 resume.release();writer.join();assert(lift_gc_collect_begin(1000000));assert(lift_gc_exclusive());
 for(unsigned i=0;i<128;i++)assert(g[dst+i]==0x5a);
 // Gate prevents new writes even before a new producer's first byte.
 std::atomic<bool> entered=false;
 std::thread newcomer([&]{begun.release();lift_gc_producer_enter();entered=true;lift_gc_producer_leave();finished.release();});begun.acquire();assert(!entered);
 lift_gc_mapping_change(0x40000000,0x10000,0);assert(!lift_gc_mapping_generation(dst,128));
 lift_gc_mapping_change(0x40000000,0x10000,1);auto second=lift_gc_mapping_generation(dst,128);assert(second&&first!=second);
 lift_gc_collect_end();finished.acquire();newcomer.join();assert(entered);
 // A queued callback is already counted before its first write.
 lift_gc_async_begin();assert(!lift_gc_collect_begin(1000000));lift_gc_async_end();
 assert(lift_gc_collect_begin(1000000));lift_gc_async_begin();assert(!lift_gc_exclusive());lift_gc_async_end();assert(lift_gc_exclusive());lift_gc_collect_end();
 // A root parks at a checkpoint and resumes only after collector exit.
 std::binary_semaphore root_ready{0};std::atomic<bool> stop=false;std::atomic<unsigned> updates=0;
 std::thread root([&]{lift_gc_producer_enter();root_ready.release();while(!stop){lift_gc_checkpoint();++updates;}lift_gc_producer_leave();});root_ready.acquire();
 assert(lift_gc_collect_begin(100000000));auto held=updates.load();for(int i=0;i<10000;i++)assert(updates==held);lift_gc_collect_end();stop=true;root.join();
 // Unsupported range and partial unmap invalidate coverage rather than infer identity.
 lift_gc_producer_enter();lift_gc_mapping_change(dst,128,0);assert(!lift_gc_mapping_generation(0x40000000,1));lift_gc_mapping_unknown();assert(!lift_gc_mapping_generation(dst,128));lift_gc_producer_leave();
 assert(!munmap(g,size));puts("PASS real fast-libc half-copy exclusion, pre-store admission, checkpoint, mapping ABA, pending/late async pin, unknown mapping exclusion");
}
