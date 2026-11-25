// SPDX-License-Identifier: GPL-3.0-or-later
// Negative controls against the actual19 queue/mapping headers and libc writer prefix.
#include <array>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <semaphore>
#include <thread>
#include <sys/mman.h>
#include "t8_invalidation_queue.h"
#include "t8_guest_memory.h"
extern "C" {
unsigned hle_guard_hits = 0;
int lift_vc_active = 1;
uint64_t lift_fast_memcpy(uint8_t*,uint64_t,uint64_t,uint64_t);
void* __real_memmove(void*,const void*,size_t);
}
static T8::InvalidationQueue queue;
static thread_local int writer_id = -1;
struct Gate { std::binary_semaphore entered{0}, proceed{0}; };
static std::array<Gate,2> gates;
static void check(bool v) { if(!v) std::abort(); }
extern "C" void lift_vc_invalidate_memory(uint64_t a,size_t n) {
 check(queue.Push(a,n).state == T8::InvalidationQueue::State::Accepted);
}
extern "C" void* __wrap_memmove(void* dst,const void* src,size_t n) {
 if(writer_id < 0) return __real_memmove(dst,src,n);
 auto* d=static_cast<unsigned char*>(dst);auto* s=static_cast<const unsigned char*>(src);
 for(size_t i=0;i<n/2;i++) d[i]=s[i];
 gates[writer_id].entered.release();
 gates[writer_id].proceed.acquire();
 for(size_t i=n/2;i<n;i++) d[i]=s[i];
 return dst;
}
int main() {
 constexpr uint64_t size=0xe0000000ULL,base=0x40000000ULL;
 auto* guest=static_cast<unsigned char*>(mmap(nullptr,size,PROT_READ|PROT_WRITE,
     MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0));
 check(guest!=MAP_FAILED);
 constexpr uint64_t src=base+0x1000,dst=base+0x2000;
 std::memset(guest+src,0x5a,128);std::memset(guest+dst,0,128);
 queue.Open(base,size);
 std::array<std::thread,2> threads;
 for(int id=0;id<2;id++) threads[id]=std::thread([=]{
  writer_id=id;check(lift_fast_memcpy(guest,dst+id*64,src+id*64,64)==dst+id*64);
 });
 for(auto& gate:gates) gate.entered.acquire();
 auto during=queue.Take();check(!during.failed && during.count==0);
 for(int id=0;id<2;id++) {
  for(int i=0;i<32;i++) check(guest[dst+id*64+i]==0x5a);
  for(int i=32;i<64;i++) check(guest[dst+id*64+i]==0);
 }
 gates[0].proceed.release();threads[0].join();
 auto first=queue.Take();check(first.count==1 && first.ranges[0].begin==dst);
 // Draining one writer's completion still says nothing about another active writer.
 auto while_second=queue.Take();check(while_second.count==0);
 check(guest[dst+96]==0);
 gates[1].proceed.release();threads[1].join();
 auto second=queue.Take();check(second.count==1 && second.ranges[0].begin==dst+64);
 for(unsigned i=0;i<128;i++) check(guest[dst+i]==0x5a);
 check(hle_guard_hits==0);
 // IsValidMapping is arena membership, not allocation identity. The same valid
 // interval cannot distinguish two logical lifetimes (no concurrent vector access).
 T8::guest_size=size;T8::guest_base=guest;T8::mapped={{0x400000,size}};
 check(T8::Mapped(dst,128));
 auto before=T8::mapped;
 T8::mapped.clear();T8::mapped={{0x400000,size}};
 check(T8::Mapped(dst,128));
 check(before[0].begin==T8::mapped[0].begin && before[0].end==T8::mapped[0].end);
 // Queue session changes on Open, not when an address is invalidated/reused.
 auto a=queue.Push(dst,128);auto b=queue.Push(dst,128);check(a.session==b.session);
 queue.Take();queue.Open(base,size);check(!queue.Current(a.session));
 std::printf("{\"two_writers_active_queue_empty\":true,\"one_completion_drained_other_active\":true,"
   "\"post_copy_notifications\":2,\"final_content_integrity\":true,"
   "\"mapped_interval_has_no_lifetime_identity\":true,\"session_only_changes_on_open\":true,"
   "\"safe_eviction_enabled\":false,\"reclaimed_bytes\":0}\n");
 T8::mapped.clear();T8::guest_base=nullptr;T8::guest_size=0;check(munmap(guest,size)==0);
}
