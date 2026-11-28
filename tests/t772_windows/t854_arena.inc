  static_assert(sizeof(void*)==8 && sizeof(uintptr_t)==8);
  constexpr u64 arena_size=0x100000000ULL;
  auto* arena=static_cast<unsigned char*>(VirtualAlloc(nullptr,arena_size,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE));
  check(arena!=nullptr,"reserve complete 4GiB arena");
  check(reinterpret_cast<uintptr_t>(arena)>0x100000000ULL,"T854 requires high host pointer proof");
  T8::guest_base=arena;T8::guest_size=arena_size;
  T8::mapped={{Core::Memory::ManagedMinimum,arena_size}};
  std::fprintf(stderr,"T854_BANK PC with Switch shim host=%p guest_size=0x%llx T351=OFF\n",arena,arena_size);
  for(auto r:cap.ranges){
   check(r.guest<=arena_size && r.size<=arena_size-r.guest,"guest range exceeds arena");
   T8::captured.push_back({r.guest,r.guest+r.size});
   for(u64 offset=0;offset<r.size;){
    auto n=std::min<u64>(8<<20,r.size-offset);auto data=cap.read(r.guest+offset,n);
    auto* host=T8::GuestToHost(r.guest+offset,n);memcpy(host,data.data(),n);
    check(memcmp(host,data.data(),n)==0,"copied range mismatch");
    std::fprintf(stderr,"T854_COPY guest=0x%llx bytes=%llu hash_source=%016llx hash_host=%016llx\n",r.guest+offset,n,XXH3_64bits(data.data(),n),XXH3_64bits(host,n));offset+=n;
   }
  }
  {auto data=cap.read(0x7ffe0000,0x10000);auto* host=T8::GuestToHost(0x7ffe0000,0x10000);check(memcmp(data.data(),host,0x10000)==0,"shared data range hash");std::fprintf(stderr,"T854_SPECIAL_RANGE 0x7ffe0000-0x7fff0000 hash=%016llx\n",XXH3_64bits(host,0x10000));}
  struct Span{u64 lo,hi;};std::vector<Span> known;for(auto r:cap.ranges)known.push_back({r.guest,r.guest+r.size});
  for(auto e:t853_accesses(cap)){
   check(T8::Mapped(e.address,e.size),"PM4 access outside guest arena");
   if(!e.write){u64 cursor=e.address;while(cursor<e.address+e.size){u64 next=cursor;for(auto r:known)if(r.lo<=cursor && cursor<r.hi)next=std::max(next,std::min(e.address+e.size,r.hi));check(next>cursor,"PM4 read before captured data or write");cursor=next;}}
   else known.push_back({e.address,e.address+e.size});
   std::fprintf(stderr,"T854_PM4 packet=0x%llx address=0x%llx bytes=%llu write=%d\n",e.packet,e.address,e.size,int(e.write));
  }
  auto require_mapped=[&](u64 a,u64 n,const char*){check(T8::Mapped(a,n),"PM4/resource coverage");};
  trace("init",lift_vc_init(window,1920,1080,arena,arena_size));
