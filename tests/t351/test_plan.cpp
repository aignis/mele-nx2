#include "t351_host_import_plan.h"
#include <cassert>
#include <cstdint>
int main(){
 using namespace T351; constexpr uint64_t M=1024*1024,arena=3584*M;Limits l{4ull*1024*M,4ull*1024*M,65536,64,16,0xffffffff,65536,16};
 assert(SingleBufferSupported(arena,0x200000,l));assert(!SingleBufferSupported(arena,0x200001,l));
 l.max_buffer=512*M;assert(!SingleBufferSupported(arena,0x200000,l));l.max_buffer=arena;l.max_allocation=arena-1;assert(!SingleBufferSupported(arena,0x200000,l));
 Range r{};assert(AlignRange(65,64,1000,64,r)&&r.offset==64&&r.size==128);assert(AlignRange(990,10,1000,64,r)&&r.offset==960&&r.size==40);assert(!AlignRange(999,2,1000,64,r));assert(!AlignRange(0,1,1000,3,r));
 uint64_t off,addr;assert(Slice(0x1234,42,arena,0x100000000ull,off,addr)&&off==0x1234&&addr==0x100001234ull);assert(!Slice(arena-1,2,arena,0,off,addr));assert(!Slice(4,2,arena,UINT64_MAX-2,off,addr));
}
