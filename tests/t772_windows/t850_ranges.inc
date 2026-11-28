  struct Region { u64 lo,hi; };
  std::vector<Region> requested, mapped;
  constexpr u64 minimum=T850ManagedMinimum, page=0x10000;
  auto& space=memory->GetAddressSpace();
  const auto usable=space.GetUsableRegions();
  check(!usable.empty(),"no usable MemoryManager ranges");
  const u64 actual_min=space.SystemManagedVirtualBase();
  std::fprintf(stderr,"T850_MIN ManagedMinimum=0x%llx runtime_min=0x%llx first_usable=0x%llx\n",minimum,actual_min,u64(usable.begin()->lower()));
  check(actual_min>=minimum && actual_min==usable.begin()->lower(),"ManagedMinimum contract");
  for(auto r:cap.ranges) {
   check(r.guest<=0x100000000ULL && r.size<=0x100000000ULL-r.guest,"capture exceeds identity arena");
   const auto lo=std::max(minimum,r.guest&~(page-1)), hi=(r.guest+r.size+page-1)&~(page-1);
   if(lo<hi)requested.push_back({lo,hi});
  }
  std::sort(requested.begin(),requested.end(),[](auto a,auto b){return a.lo<b.lo;});
  std::vector<Region> merged;
  for(auto r:requested) {if(!merged.empty() && r.lo<=merged.back().hi)merged.back().hi=std::max(merged.back().hi,r.hi);else merged.push_back(r);}
  for(auto r:merged) for(auto u:usable) {
   u64 a=std::max(r.lo,u64(u.lower())),end=std::min(r.hi,u64(u.upper()));
   while(a<end) {
    MEMORY_BASIC_INFORMATION win{};
    check(::VirtualQuery(reinterpret_cast<void*>(a),&win,sizeof(win))!=0,"Windows reservation query");
    const u64 next=std::min(end,reinterpret_cast<u64>(win.BaseAddress)+win.RegionSize);
    check(next>a,"reservation query progress");
    // Only MemoryManager-owned uncommitted placeholders. This excludes all Windows
    // committed regions, including KUSER_SHARED_DATA, without assuming their VA.
    const u64 lo=(a+page-1)&~(page-1), hi=next&~(page-1);
    if(win.State==MEM_RESERVE && win.AllocationProtect==PAGE_NOACCESS && lo<hi) {
     check(memory->IsValidMapping(lo,hi-lo),"MemoryManager full-range capacity");
     mapped.push_back({lo,hi});
     std::fprintf(stderr,"T850_MAP_PLAN [0x%llx,0x%llx) bytes=%llu AllocationBase=%p State=0x%lx Protect=0x%lx\n",lo,hi,hi-lo,win.AllocationBase,win.State,win.Protect);
    }
    a=next;
   }
  }
  auto require_mapped=[&](u64 a,u64 n,const char* command) {
   check(n<=UINT64_MAX-a,"referenced range overflow");
   u64 cursor=a;
   for(auto r:mapped) {if(r.lo<=cursor && cursor<r.hi)cursor=std::min(a+n,r.hi);if(cursor==a+n)return;}
   std::fprintf(stderr,"T850_MISSING command=%s address=0x%llx bytes=0x%llx first_missing=0x%llx\n",command,a,n,cursor);
   check(false,"referenced capture bytes excluded by host reservation");
  };
  u64 omitted=0,copied=0;
  // Log omissions from original capture bytes, rather than aligned padding.
  for(auto c:cap.ranges) {
   u64 cursor=c.guest,end=c.guest+c.size;
   for(auto r:mapped) {
    auto lo=std::max(c.guest,r.lo),hi=std::min(end,r.hi);if(lo>=hi)continue;
    if(cursor<lo) {std::fprintf(stderr,"T850_OMIT [0x%llx,0x%llx) bytes=%llu\n",cursor,lo,lo-cursor);omitted+=lo-cursor;}
    cursor=hi;
   }
   if(cursor<end) {std::fprintf(stderr,"T850_OMIT [0x%llx,0x%llx) bytes=%llu\n",cursor,end,end-cursor);omitted+=end-cursor;}
  }
  std::fprintf(stderr,"T850_OMITTED_BYTES %llu\n",omitted);
  for(auto sub:cap.submits) {require_mapped(sub.dcb,sub.dcb_bytes,"DCB snapshot/poison");if(sub.ccb_bytes)require_mapped(sub.ccb,sub.ccb_bytes,"CCB snapshot/poison");}
  for(auto r:mapped) {
   auto n=r.hi-r.lo;auto physical=memory->Allocate(0,memory->GetTotalDirectSize(),n,page,0);check(physical!=PAddr(-1),"physical allocation");void* actual=nullptr;
   auto rc=memory->MapMemory(&actual,r.lo,n,Core::MemoryProt::CpuReadWrite|Core::MemoryProt::GpuReadWrite,Core::MemoryMapFlags::Fixed|Core::MemoryMapFlags::NoOverwrite,Core::VMAType::Direct,"T850 native capture",false,physical,page);
   check(rc==0 && reinterpret_cast<u64>(actual)==r.lo,"identity guest mapping");
  }
  for(auto c:cap.ranges) for(auto r:mapped) {
   auto a=std::max(c.guest,r.lo),end=std::min(c.guest+c.size,r.hi);
   while(a<end) {auto n=std::min<u64>(8<<20,end-a);auto data=cap.read(a,n);memcpy(reinterpret_cast<void*>(a),data.data(),n);copied+=n;a+=n;}
  }
  std::fprintf(stderr,"T850_COPIED_BYTES %llu\n",copied);
