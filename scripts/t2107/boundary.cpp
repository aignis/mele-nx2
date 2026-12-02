// Boundary tests of the exact upstream SharpFetch representation, not an activated port.
#include <cassert>
#include <cstdio>
#include "shader_recompiler/resource.h"
#include "shader_recompiler/ir/passes/srt_runtime.h"
using namespace Shader;
template<class T> void Check(unsigned n) {
 constexpr unsigned N=sizeof(T)/4;
 std::array<u32,32> flat{};for(unsigned i=0;i<flat.size();++i)flat[i]=0x12340000+i;
 for(bool scattered:{false,true})for(unsigned mask=0;mask<(1u<<N);++mask){
  SharpFetch<T> fetch{};std::array<u32,N> expected{};
  for(unsigned i=0;i<N;++i){fetch.offsets[i]=scattered?i*3:i;fetch.immediates[i]=0xabc00000+i;expected[i]=(mask&(1u<<i))?flat[fetch.offsets[i]]:fetch.immediates[i];}
  fetch.load_mask=mask;T result{};assert(fetch.Fetch(flat.data(),&result));assert(!memcmp(&result,expected.data(),sizeof(T)));
  for(unsigned i=0;i<N;++i){auto bad=fetch;bad.offsets[i]=UNKNOWN_LOCATION;T prior=result;assert(!bad.Fetch(flat.data(),&result));assert(!memcmp(&prior,&result,sizeof(T)));}
 }
 printf("PASS SharpFetch %u dwords: contiguous/scattered, all %u immediate/load masks, unknowns without partial writes\n",N,1u<<N);
}
int main(){
 Check<AmdGpu::Buffer>(4);Check<AmdGpu::Image>(8);Check<AmdGpu::Sampler>(4);
 SharpFetch<AmdGpu::Image> partial{};std::array<u32,8> flat{};for(unsigned i=4;i<8;++i)partial.offsets[i]=UNKNOWN_LOCATION;
 AmdGpu::Image image{};assert(partial.Fetch<4>(flat.data(),&image));assert(!partial.Fetch(flat.data(),&image));
 std::array<u32,32> arena{};arena[4]=0xcafef00d;T8::guest_base=(unsigned char*)arena.data();T8::guest_size=sizeof(arena);T8::mapped={{16,20}};
 assert(SrtSafeRead<u32>(16)==0xcafef00d);assert(SrtSafeRead<u32>(20)==0);assert(SrtSafeRead<u32>(18)==0);assert(SrtSafeRead<u32>(~u64(0)-1)==0);
 puts("PASS existing mapped SRT reads; this does not demonstrate discovery/flatten/patch integration");
}
