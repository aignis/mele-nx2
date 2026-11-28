#ifndef NOMINMAX
#define NOMINMAX
#endif
#include <windows.h>
#include <psapi.h>
#include <cstdio>
#include <cstdint>
static void t800_va(const char* stage) {
 for(uintptr_t a=0x400000;a<0x100000000ULL;) {
  MEMORY_BASIC_INFORMATION m{};
  if(!VirtualQuery(reinterpret_cast<void*>(a),&m,sizeof(m))) {std::fprintf(stderr,"T800_VA stage=%s query_error=%lu addr=%llx\n",stage,GetLastError(),(unsigned long long)a);break;}
  auto lo=reinterpret_cast<uintptr_t>(m.BaseAddress),hi=lo+m.RegionSize;
  char module[32768]{},file[32768]{}; HMODULE owner{};
  if(m.State!=MEM_FREE) {
   if(GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS|GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,reinterpret_cast<LPCSTR>(a),&owner)) GetModuleFileNameA(owner,module,sizeof(module));
   K32GetMappedFileNameA(GetCurrentProcess(),reinterpret_cast<void*>(a),file,sizeof(file));
  }
  uintptr_t alloc_end=hi;
  if(m.AllocationBase) { MEMORY_BASIC_INFORMATION tail{}; while(VirtualQuery(reinterpret_cast<void*>(alloc_end),&tail,sizeof(tail)) && tail.AllocationBase==m.AllocationBase && tail.RegionSize) alloc_end=reinterpret_cast<uintptr_t>(tail.BaseAddress)+tail.RegionSize; }
  std::fprintf(stderr,"T800_VA stage=%s range=[0x%llx,0x%llx) AllocationBase=0x%llx allocation_end=0x%llx State=0x%lx Type=0x%lx Protect=0x%lx AllocationProtect=0x%lx module=%s file=%s\n",stage,(unsigned long long)lo,(unsigned long long)hi,(unsigned long long)reinterpret_cast<uintptr_t>(m.AllocationBase),(unsigned long long)alloc_end,m.State,m.Type,m.Protect,m.AllocationProtect,module,file);
  if(hi<=a)break; a=hi;
 }
 std::fflush(stderr);
}
static void t800_heap_owner() {
 HANDLE heaps[1024]{}; DWORD n=GetProcessHeaps(1024,heaps);
 for(DWORD i=0;i<n && i<1024;++i) {
  if(!HeapLock(heaps[i]))continue;
  PROCESS_HEAP_ENTRY e{}; size_t matches=0;
  while(HeapWalk(heaps[i],&e)) {
   auto p=reinterpret_cast<uintptr_t>(e.lpData);
   if(p<0x600000 && p+e.cbData>0x400000) {
    if(matches++<16)std::fprintf(stderr,"T800_HEAP heap=%p flags=0x%x data=%p bytes=0x%lx region=%u first=%p last=%p\n",heaps[i],e.wFlags,e.lpData,e.cbData,e.iRegionIndex,e.Region.lpFirstBlock,e.Region.lpLastBlock);
   }
  }
  HeapUnlock(heaps[i]);
  if(matches)std::fprintf(stderr,"T800_HEAP heap=%p matching_entries=%zu\n",heaps[i],matches);
 }
}
