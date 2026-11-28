  const auto accesses=t853_accesses(cap);
  std::vector<Region> prior_writes, added;
  auto covered=[&](u64 a,u64 n,const std::vector<Region>& spans) {
   u64 cursor=a;while(cursor<a+n) {u64 next=cursor;for(auto r:spans)if(r.lo<=cursor && cursor<r.hi)next=std::max(next,std::min(a+n,r.hi));if(next==cursor)return false;cursor=next;}return true;
  };
  for(auto e:accesses) {
   if(!e.size)continue;
   if(!e.write) {
    if(!covered(e.address,e.size,mapped) && !covered(e.address,e.size,prior_writes)) {
     std::fprintf(stderr,"T853_STOP packet=0x%llx opcode=0x%x read=0x%llx bytes=%llu initial_contents_unknown\n",e.packet,e.opcode,e.address,e.size);check(false,"T853 read before captured data or preceding write");
    }
    if(!cap.contains(e.address,e.size))std::fprintf(stderr,"T853_WRITE_BEFORE_READ packet=0x%llx address=0x%llx bytes=%llu\n",e.packet,e.address,e.size);
    continue;
   }
   if(!covered(e.address,e.size,mapped)) {
    std::fprintf(stderr,"T853_OUTPUT packet=0x%llx opcode=0x%x destination=0x%llx bytes=%llu captured=%d\n",e.packet,e.opcode,e.address,e.size,int(cap.contains(e.address,e.size)));
    const u64 end=(e.address+e.size+page-1)&~(page-1);
    for(u64 a=e.address&~(page-1);a<end;a+=page) {
     if(covered(a,page,mapped) || covered(a,page,added))continue;
     check(a>=minimum && a+page<=0x100000000ULL,"T853 output outside identity arena");
     MEMORY_BASIC_INFORMATION w{};check(::VirtualQuery(reinterpret_cast<void*>(a),&w,sizeof(w))!=0,"T853 output query");
     bool available=false;for(auto u:usable)if(u.lower()<=a && a+page<=u.upper())available=true;
     check(available && memory->IsValidMapping(a,page) && w.State==MEM_RESERVE && w.AllocationProtect==PAGE_NOACCESS && reinterpret_cast<u64>(w.BaseAddress)+w.RegionSize>=a+page,"T853 output page unavailable");
     added.push_back({a,a+page});
     std::fprintf(stderr,"T853_ADDED_BACKING packet=0x%llx destination=0x%llx bytes=%llu page=[0x%llx,0x%llx) AllocationBase=%p\n",e.packet,e.address,e.size,a,a+page,w.AllocationBase);
    }
   }
   prior_writes.push_back({e.address,e.address+e.size});
  }
  // Extra pages are output backing only. They are never filled from invented data.
  // Retain the existing runtime assertions for all shader/resource accesses.
  u64 added_bytes=0;for(auto r:added){mapped.push_back(r);added_bytes+=r.hi-r.lo;}
  std::sort(mapped.begin(),mapped.end(),[](auto a,auto b){return a.lo<b.lo;});
  std::fprintf(stderr,"T853_ADDED_BYTES %llu planned_accesses=%zu\n",added_bytes,accesses.size());
