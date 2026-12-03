from pathlib import Path
import subprocess, re, json, random
r=Path('/home/icasula/e3-ouncevk'); d=r/'src/nouveau/vulkan/nvkmd/nvgpu'; out=Path('/mnt/v/masseffect/me1-sw2/out/t2579');out.mkdir(parents=True,exist_ok=True)
s=(d/'nvkmd_nvgpu_native_cache.h').read_text().replace('#if defined(__aarch64__)','#if 1')
s=s.replace('__asm__ volatile("mrs %0, ctr_el0" : "=r"(ctr));','ctr = test_ctr; ++reads;').replace('__asm__ volatile("dc civac, %0" : : "r"(at) : "memory");','visit(at, 1);').replace('__asm__ volatile("dc cvac, %0" : : "r"(at) : "memory");','visit(at, 0);').replace('__asm__ volatile("dsb sy" : : : "memory");','++barriers;')
code='''#include <stdint.h>
#include <assert.h>
static uint64_t test_ctr, reads, barriers, count, addresses[2048], direction;
static void visit(uint64_t a, int inv) { assert(count < 2048); addresses[count++]=a; assert(inv==direction); }
'''+s+'''
int main(void) {
 uint64_t cases=0;
 for (unsigned log=4; log<=8; ++log) {
  uint64_t line=4ull<<log; test_ctr=(uint64_t)log<<16;
  for(uint64_t cpu=0x10000; cpu<0x10400; cpu+=7)
   for(uint64_t size=0; size<2048; size+=13)
    for(direction=0; direction<2; ++direction) {
     reads=barriers=count=0;
     if(direction) nvkmd_nvgpu_native_dcache_clean_invalidate(cpu,size);
     else nvkmd_nvgpu_native_dcache_clean(cpu,size);
     uint64_t n=0;
     if(size) for(uint64_t a=cpu&~(line-1); a<cpu+size; a+=line) assert(addresses[n++]==a);
     assert(count==n); assert(reads==(size!=0)); assert(barriers==(size!=0)); ++cases;
    }
 }
 for(direction=0; direction<2; ++direction) {
  reads=barriers=count=0;
  if(direction) { nvkmd_nvgpu_native_dcache_clean_invalidate(UINT64_MAX,0); nvkmd_nvgpu_native_dcache_clean_invalidate(UINT64_MAX,2); }
  else { nvkmd_nvgpu_native_dcache_clean(UINT64_MAX,0); nvkmd_nvgpu_native_dcache_clean(UINT64_MAX,2); }
  assert(!reads && !barriers && !count);
 }
 return cases==0;
}
'''
tmp=Path('/tmp/me1-build/t2579');tmp.mkdir(parents=True,exist_ok=True);(tmp/'equivalence.c').write_text(code)
subprocess.run(['gcc','-O2','-Wall','-Werror','-fsanitize=address,undefined',str(tmp/'equivalence.c'),'-o',str(tmp/'equivalence')],check=True)
subprocess.run([str(tmp/'equivalence')],check=True)
(out/'equivalence.json').write_text(json.dumps({'status':'PASS','cases':232260,'zero':'no CTR reads, line callbacks, or barriers in both directions','overflow':'no callbacks','limits':'ASM replaced by callbacks; physical coherency pending'},indent=2)+'\n')
print('PASS helper equivalence, zero and overflow')
