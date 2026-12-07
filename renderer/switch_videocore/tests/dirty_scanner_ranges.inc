// SPDX-License-Identifier: GPL-3.0-or-later
// Scanner contract fixture used by dirty_scanner_regressions.cpp. No Vulkan device.
#include <cassert>
#include <chrono>
#include <condition_variable>
#include <cstring>
#include <iostream>
#include <map>
#include <sys/mman.h>
#include <thread>
#include <vector>
#include T2093_HEADER

namespace Vulkan { class Rasterizer { public: void* env{}; }; }
using Scanner = VideoCore::DirtyScanner;
static void require(bool b, const char* message) { if (!b) throw std::runtime_error(message); }
struct Fixture {
    static constexpr VAddr Base = 0x50000000;
    static constexpr size_t Bytes = 16*1024*1024;
    Scanner scanner;
    Vulkan::Rasterizer raster;
    std::thread::id owner = std::this_thread::get_id();
    std::map<VAddr,unsigned> invalidated;
    bool gpu_owned = false, callback_reenters = true;
    Fixture() {
        void* p=mmap((void*)Base,Bytes,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
        require(p==(void*)Base,"fixture mapping unavailable");
        memset(p,0x21,Bytes); raster.env=this;
        scanner.Bind(&raster,[](Vulkan::Rasterizer* r,VAddr a,u64 n){
            auto& e=*(Fixture*)r->env; ++e.invalidated[a];
            // R1: real invalidation callback reenters notification, must not
            // create a fresh external write or defeat memoization.
            if(e.callback_reenters)e.scanner.NotifyWrite(a,n);
            return true;
        },[](Vulkan::Rasterizer*,VAddr,u64){return false;},this,
        [](const void* ctx){return ((const Fixture*)ctx)->owner==std::this_thread::get_id();},
        [](Vulkan::Rasterizer* r,VAddr,u64){return ((Fixture*)r->env)->gpu_owned;});
        T8::Diag::options[T8_DIAG_HASH]=T8_HASH_TRACKED;
        ++T8::Diag::hash_revision;
    }
    ~Fixture(){munmap((void*)Base,Bytes);}
    VAddr a(unsigned n) {return Base+4096*n;}
    void image(unsigned id,unsigned page,unsigned pages=1){scanner.ScanImage(id,a(page),4096*pages);}
    void write(unsigned page,u8 value){*(u8*)a(page)=value;scanner.NotifyWrite(a(page),1);}
    u64 visits() {auto c=scanner.GetTotalCounters();return c.gen_skips+c.bytes_hashed/4096;}
};

static void regressions(){
#ifndef T2093_REFERENCE
    { Fixture e; e.image(1,0);e.image(2,8);auto v=e.visits();e.image(1,0);require(e.visits()==v,"R1 reentrant notification invalidates review");
      e.write(0,0x42);e.image(2,8);require(e.visits()==v,"disjoint review lost");e.image(1,0);require(e.invalidated[e.a(0)]==2,"first rewrite missed");
      e.write(0,0x43);e.image(1,0);require(e.invalidated[e.a(0)]==3,"same-frame rewrite missed"); }
    { Fixture e;e.image(1,0,2);e.image(2,1,2);e.image(3,8);auto v=e.visits();e.write(1,0x42);e.image(3,8);require(e.visits()==v,"disjoint after overlap lost");e.image(1,0,2);e.image(2,1,2);require(e.visits()==v+4,"overlapping reviews not both removed");require(e.invalidated[e.a(1)]==2,"overlap invalidation incorrect"); }
    { Fixture e;e.image(1,0);e.image(2,8);e.write(0,0x42);e.scanner.Scan(e.a(0),4096);auto v=e.visits();e.image(2,8);require(e.visits()==v,"buffer changed disjoint review");e.image(1,0);require(e.visits()==v+1,"buffer consumed image notification");require(e.invalidated[e.a(0)]==2,"R4 buffer path did not invalidate image alias"); }
    { Fixture e;e.scanner.ScanImage(1,e.a(0),16);e.scanner.ScanImage(2,e.a(0)+2048,16);auto v=e.visits();e.write(0,0x42);e.scanner.ScanImage(2,e.a(0)+2048,16);require(e.visits()==v+1,"same-page alias review survived"); }
    { Fixture e;e.image(1,0);e.scanner.OnUnmap(e.a(0),4096);e.image(1,0);require(e.invalidated[e.a(0)]==2,"identical GPU-thread remap did not invalidate");std::thread t([&]{e.scanner.OnUnmap(e.a(0),4096);});t.join();e.image(1,0);require(e.invalidated[e.a(0)]==3,"identical queued remap did not invalidate"); }
    { Fixture e;e.image(1,0);e.image(2,8);for(unsigned n=0;n<257;++n)e.scanner.NotifyWrite(e.a(4),1);auto v=e.visits();e.image(2,8);require(e.visits()==v+1,"bounded queue overflow did not reset");v=e.visits();e.scanner.NotifyWrite(UINT64_MAX-8,16);e.image(2,8);require(e.visits()==v+1,"arithmetic overflow did not reset");v=e.visits();e.scanner.NotifyExternalChange();e.image(2,8);require(e.visits()==v+1,"unknown invalidation did not reset"); }
    { Fixture e;e.gpu_owned=true;e.image(1,0);require(e.invalidated.empty(),"GPU-owned bytes invalidated");e.write(0,0x55);e.image(1,0);require(e.invalidated.empty(),"GPU-owned write invalidated");e.gpu_owned=false;e.scanner.AdvanceFrame();e.image(1,0);require(e.invalidated[e.a(0)]==1,"released GPU ownership not scanned"); }
    { Fixture e; // R3b: staged bytes, never host bytes, establish upload hash; gen unchanged.
      e.scanner.Scan(e.a(0),4096);std::vector<u8> staging(4096,0x66);auto gen=e.scanner.CurrentGen();
      e.scanner.OnUploadStaged(e.a(0),staging.data(),4096);
      require(e.scanner.InspectEntryForTest(e.a(0))->hash==XXH3_64bits(staging.data(),4096),"R3b staged hash mismatch");require(e.scanner.CurrentGen()==gen,"R3b upload changed gen");
      e.scanner.NotifyWrite(e.a(0),1);e.scanner.Scan(e.a(0),4096);require(e.invalidated[e.a(0)]==2,"R3b host differs from staging missed"); }
    { Fixture e; // Publication during hash completion must survive until next image call.
      std::mutex m;std::condition_variable cv;bool hash_done=false,written=false;
      e.scanner.after_hash_hook=[&](VAddr){std::unique_lock lk(m);hash_done=true;cv.notify_one();cv.wait(lk,[&]{return written;});};
      std::thread writer([&]{std::unique_lock lk(m);cv.wait(lk,[&]{return hash_done;});e.write(0,0x7a);written=true;cv.notify_one();});
      e.image(1,0);writer.join();e.scanner.after_hash_hook=nullptr;e.image(1,0);require(e.invalidated[e.a(0)]==2,"write during hash completion lost"); }
    { Fixture e;e.image(1,0);auto v=e.visits();e.scanner.ScanImage(1,e.a(8),4096);require(e.visits()==v+1,"UID changed range reused old review");
      v=e.visits();T8::Diag::options[T8_DIAG_HASH]=T8_HASH_FULL;++T8::Diag::hash_revision;e.image(1,8);e.image(1,8);require(e.visits()==v+2,"FULL mode memoized");
      T8::Diag::options[T8_DIAG_HASH]=T8_HASH_TRACKED;++T8::Diag::hash_revision;e.image(1,8);auto h=e.scanner.GetTotalCounters().bytes_hashed;
      for(unsigned i=0;i<Scanner::SafetyFrames;++i)e.scanner.AdvanceFrame();e.image(1,8);require(e.scanner.GetTotalCounters().bytes_hashed==h+4096,"SafetyFrames suppressed"); }
    { Fixture e; e.image(1,0); // concurrent producer burst stays bounded, then exact post-join hash.
      std::thread writer([&]{for(unsigned i=0;i<10000;++i)e.scanner.NotifyWrite(e.a(0),1);});
      for(unsigned i=0;i<10000;++i)e.image(1,0);writer.join();e.write(0,0x61);e.image(1,0);require(e.invalidated[e.a(0)]==2,"concurrent notifications lost"); }
    { Fixture e; constexpr unsigned N=64,Pages=4; // R1.2a: cross-frame O(1) skip + staggered SafetyFrames + untracked catch.
      for(unsigned i=0;i<N;++i)e.image(100+i,Pages*i,Pages);
      auto c0=e.scanner.GetTotalCounters();
      require(c0.scan_calls==N&&c0.pages_visited==N*Pages,"R1.2a initial scan count mismatch");
      for(unsigned i=0;i<N;++i)*(u8*)e.a(Pages*i)^=0xff;
      u64 max_per_frame=0;
      for(unsigned f=0;f<Scanner::SafetyFrames;++f){
          e.scanner.AdvanceFrame();
          auto before=e.scanner.GetTotalCounters().scan_calls;
          for(unsigned i=0;i<N;++i)e.image(100+i,Pages*i,Pages);
          auto step=e.scanner.GetTotalCounters().scan_calls-before;
          if(step>max_per_frame)max_per_frame=step;
      }
      auto c1=e.scanner.GetTotalCounters();
      require(max_per_frame<N,"R1.2a safety scan spiked instead of staggering");
      require(c1.scan_calls-c0.scan_calls==N,"R1.2a cross-frame skip or safety count mismatch");
      require(c1.pages_visited-c0.pages_visited==N*Pages,"R1.2a visited unexpected pages during skip window");
      require(c1.invalidations-c0.invalidations==N,"R1.2a staggered safety missed untracked mutations");
      u64 max_steady=0;
      for(unsigned f=0;f<Scanner::SafetyFrames;++f){
          e.scanner.AdvanceFrame();
          auto before=e.scanner.GetTotalCounters().scan_calls;
          for(unsigned i=0;i<N;++i)e.image(100+i,Pages*i,Pages);
          auto step=e.scanner.GetTotalCounters().scan_calls-before;
          if(step>max_steady)max_steady=step;
      }
      auto c2=e.scanner.GetTotalCounters();
      require(max_steady<N,"R1.2a steady-state safety scan spiked");
      require(c2.scan_calls-c1.scan_calls==N,"R1.2a steady-state skip count mismatch");
      require(c2.invalidations==c1.invalidations,"R1.2a unexpected invalidation on clean frames"); }
    { Fixture e; e.image(1,0);e.image(2,8); // R1.2a: zero false negatives across frames, GPU ownership, SAMPLED mode.
      e.write(0,0x42);e.scanner.AdvanceFrame();
      auto c0=e.scanner.GetTotalCounters();
      e.image(2,8);
      require(e.scanner.GetTotalCounters().scan_calls==c0.scan_calls,"R1.2a disjoint clean image lost across frame");
      e.image(1,0);
      require(e.scanner.GetTotalCounters().scan_calls==c0.scan_calls+1,"R1.2a dirty image skipped across frame");
      require(e.invalidated[e.a(0)]==2,"R1.2a cross-frame write missed"); }
    { Fixture e; e.gpu_owned=true;e.image(1,0);e.gpu_owned=false;e.scanner.AdvanceFrame();
      auto c0=e.scanner.GetTotalCounters();e.image(1,0);
      require(e.scanner.GetTotalCounters().scan_calls==c0.scan_calls+1,"R1.2a GPU-owned skipped across frame");
      require(e.invalidated[e.a(0)]==1,"R1.2a GPU-owned release missed across frame"); }
    { Fixture e; T8::Diag::options[T8_DIAG_HASH]=T8_HASH_SAMPLED;++T8::Diag::hash_revision;T8::Diag::frame.store(0);
      e.image(1,0);auto h0=e.scanner.GetTotalCounters().bytes_hashed;
      for(unsigned f=0;f<4;++f)e.scanner.AdvanceFrame();
      e.image(1,0);require(e.scanner.GetTotalCounters().bytes_hashed==h0+4096,"R1.2a SAMPLED skipped across frame");
      T8::Diag::options[T8_DIAG_HASH]=T8_HASH_TRACKED;++T8::Diag::hash_revision; }
    std::cout<<"REGRESSIONS_PASS disjoint overlap rewrite buffer-before-image shared-page remap queue-overflow arithmetic-overflow unknown-reset GPU-ownership R1 R3b R4 concurrent mode-reset SafetyFrames UID-range R1.2a-skip R1.2a-safety R1.2a-modes\n";
#endif
}
static void benchmark(){Fixture e;constexpr unsigned Images=128,Pages=4,Rounds=600;
    for(unsigned i=0;i<Images;++i)e.image(i,Pages*i,Pages);
    auto expected=e.invalidated;
    auto inv=e.scanner.GetTotalCounters().invalidations,visits=e.visits();auto ns=T8::Profile::scan.load();
    auto wall=std::chrono::steady_clock::now();
    for(unsigned r=0;r<Rounds;++r){unsigned target=r%Images;++expected[e.a(Pages*target)];e.write(Pages*target,u8(*(u8*)e.a(Pages*target)^0xff));for(unsigned i=0;i<Images;++i)e.image(i,Pages*i,Pages);}
    auto elapsed=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-wall).count();
    auto delta=e.scanner.GetTotalCounters().invalidations-inv;
    require(delta==Rounds,"benchmark missed necessary invalidations");
    require(e.invalidated==expected,"benchmark invalidated wrong page or wrong number of times");
    std::cout<<"BENCH "<<e.visits()-visits<<" "<<T8::Profile::scan.load()-ns<<" "<<delta<<" "<<elapsed<<"\n";
}
int main(){try{regressions();benchmark();return 0;}catch(const std::exception& e){std::cerr<<e.what()<<"\n";return 1;}}
