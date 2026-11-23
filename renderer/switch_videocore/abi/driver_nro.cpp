// SPDX-License-Identifier: GPL-3.0-or-later
// Frozen-capture validation DRIVER. All GPU ownership lives in the linked six-function backend.
#define u128 nx_u128
#include <switch.h>
#undef u128
#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <memory>
#include <string>
#include <vector>
#include <unistd.h>
#include <malloc.h>
#include <exception>
#include <cerrno>
#include "switch_diag.h"
#include "lift_videocore_abi.h"
#include "renderer/replay/pm4_alloc_probe.h"
namespace Replay {
#include "renderer/replay/capture.h"
}
#ifndef T8B_LIBRARY_SHA256
#error Driver must identify the exact linked archive
#endif
extern "C" {uint32_t __nx_applet_type=AppletType_Default;uint32_t __nx_heap_size=0;}
namespace {
uint64_t ticks(){uint64_t t;asm volatile("mrs %0, cntpct_el0":"=r"(t));return t;}
uint64_t frequency(){uint64_t f;asm volatile("mrs %0, cntfrq_el0":"=r"(f));return f;}
double elapsed(uint64_t start){return double(ticks()-start)*1000.0/double(frequency());}
void sync_log(){if(lift_log_fd()>=0)::fsync(lift_log_fd());}
void require(bool yes,const char* text){if(!yes)throw std::runtime_error(text);}
template<class F>void call(const char* operation,F function){t8b_diag_printf("T8B_DRIVER BEGIN %s tick=%llu\n",operation,(unsigned long long)ticks());sync_log();auto start=ticks();int rc=function();t8b_diag_printf("T8B_DRIVER END %s return=%d ms=%.3f\n",operation,rc,elapsed(start));sync_log();require(rc==0,operation);}
struct Backend {
 bool initialized=false;
 void stop(){if(!initialized)return;t8b_diag_printf("T8B_DRIVER BEGIN shutdown\n");sync_log();auto start=ticks();lift_vc_shutdown();initialized=false;t8b_diag_printf("T8B_DRIVER END shutdown return=void ms=%.3f\n",elapsed(start));sync_log();}
 ~Backend(){stop();}
};
int run(int argc,char** argv){
 const char* capture=argc>1?argv[1]:"sdmc:/me1/flip_1686.me1cap";unsigned seconds=30;
 if(argc>2){size_t parsed=0;auto n=std::stoul(argv[2],&parsed,10);require(parsed==std::strlen(argv[2]) && n>=1 && n<=600,"timeout must be1..600 seconds");seconds=unsigned(n);}
 t8b_diag_printf("T8B_DRIVER START base=13433aad73030e740a13d0170a7e182427e99505 diagnostic=1 library_sha256=%s\n",T8B_LIBRARY_SHA256);
 t8b_diag_printf("T8B_DRIVER capture=%s frozen_single_frame=1 viewer_timeout_seconds=%u starts_after_first_present=1\n",capture,seconds);sync_log();
 auto start=ticks();Replay::Capture cap(capture);uint64_t end=0;
 for(auto r:cap.ranges){require(r.size<=UINT64_MAX-r.guest,"capture range overflow");end=std::max(end,r.guest+r.size);}
 constexpr uint64_t align=0x10000;require(end>0x400000 && end<=0x100000000ULL,"capture outside32-bit arena");end=(end+align-1)&~(align-1);
 require(!cap.submits.empty(),"capture has no submits");
 t8b_diag_printf("T8B_DRIVER HEADER bytes=%zu submits=%zu ranges=%zu arena_bytes=%llu ms=%.3f\n",cap.file_size,cap.submits.size(),cap.ranges.size(),(unsigned long long)end,elapsed(start));sync_log();
 t8b_diag_mark("T8B_DIAG BEGIN arena");
 u64 total=0,used=0;svcGetInfo(&total,InfoType_TotalMemorySize,CUR_PROCESS_HANDLE,0);svcGetInfo(&used,InfoType_UsedMemorySize,CUR_PROCESS_HANDLE,0);
 t8b_diag_printf("T8B_DIAG HEAP override=%d base=%p bytes=%llu total=%llu used=%llu requested=%llu\n",envHasHeapOverride(),envGetHeapOverrideAddr(),(unsigned long long)envGetHeapOverrideSize(),(unsigned long long)total,(unsigned long long)used,(unsigned long long)end);
 start=ticks();errno=0;void* block=std::malloc(size_t(end+align-1));
 t8b_diag_printf("T8B_DIAG malloc size=%llu result=%p errno=%d\n",(unsigned long long)(end+align-1),block,errno);
 if(!block){errno=0;block=aligned_alloc(align,size_t(end));t8b_diag_printf("T8B_DIAG aligned_alloc64K result=%p errno=%d\n",block,errno);}
 std::unique_ptr<void,decltype(&std::free)> raw(block,&std::free);require(bool(raw),"guest arena allocation failed");
 auto* arena=reinterpret_cast<uint8_t*>((reinterpret_cast<uintptr_t>(raw.get())+align-1)&~uintptr_t(align-1));std::memset(arena,0,size_t(end));
 t8b_diag_printf("T8B_DRIVER ARENA pointer=%p size=%llu alignment=64KiB ms=%.3f owner=driver backend_borrows=1\n",arena,(unsigned long long)end,elapsed(start));sync_log();
 t8b_diag_mark("T8B_DIAG END arena");t8b_diag_mark("T8B_DIAG BEGIN capture_load");
 start=ticks();uint64_t loaded=0,next_progress=128ULL<<20;
 for(auto r:cap.ranges)for(uint64_t off=0;off<r.size;){auto n=std::min<uint64_t>(8<<20,r.size-off);auto bytes=cap.read(r.guest+off,n);std::memcpy(arena+r.guest+off,bytes.data(),size_t(n));off+=n;loaded+=n;
  if(loaded>=next_progress){t8b_diag_printf("T8B_DRIVER LOAD bytes=%llu ms=%.3f\n",(unsigned long long)loaded,elapsed(start));sync_log();next_progress=loaded+(128ULL<<20);}}
 t8b_diag_printf("T8B_DRIVER LOADED payload_bytes=%llu ms=%.3f\n",(unsigned long long)loaded,elapsed(start));sync_log();
 t8b_diag_mark("T8B_DIAG END capture_load");
 // Declare after arena: shutdown always precedes freeing guest resources, including on exceptions.
 Backend backend;call("init",[&]{return lift_vc_init(nwindowGetDefault(),1920,1080,arena,size_t(end));});backend.initialized=true;
 // Fixture metadata from verified T5 flip1686 VideoOut record, NOT inferred from an output screenshot.
 const uint64_t target=0x56420000;const LiftVcBufferAttr attr{0x80000000,0,1920,1080,1920};
 t8b_diag_printf("T8B_DRIVER FIXTURE index=0 target=0x56420000 format=A8R8G8B8Srgb tile=0 size=1920x1080 pitch=1920\n");
 call("register_buffers",[&]{return lift_vc_register_buffers(0,1,&target,&attr);});
 for(size_t i=0;i<cap.submits.size();++i){auto s=cap.submits[i];require(s.dcb_bytes && !(s.dcb_bytes&3) && !(s.ccb_bytes&3),"invalid command byte count");require(s.dcb_bytes/4<=0xfffff && s.ccb_bytes/4<=0xfffff,"command span exceeds upstream size limit");require(s.dcb<=end && s.dcb_bytes<=end-s.dcb && s.ccb<=end && s.ccb_bytes<=end-s.ccb,"command range outside arena");
  LiftVcSpan d{s.dcb,reinterpret_cast<const uint32_t*>(arena+s.dcb),uint32_t(s.dcb_bytes/4)};LiftVcSpan c=s.ccb_bytes?LiftVcSpan{s.ccb,reinterpret_cast<const uint32_t*>(arena+s.ccb),uint32_t(s.ccb_bytes/4)}:LiftVcSpan{0,nullptr,0};
  t8b_diag_printf("T8B_DRIVER SUBMIT index=%zu dcb=0x%llx dwords=%u ccb=0x%llx dwords=%u\n",i,(unsigned long long)d.guest_addr,d.dwords,(unsigned long long)c.guest_addr,c.dwords);
  call("submit_gfx",[&]{return lift_vc_submit_gfx(&d,1,&c,1);});}
 uint64_t flip=1;call("present",[&]{return lift_vc_present(0,flip++);});
 const auto controlled=cap.submits.front().dcb;t8b_diag_printf("T8B_DRIVER BEGIN invalidate_memory address=0x%llx size=4\n",(unsigned long long)controlled);sync_log();start=ticks();lift_vc_invalidate_memory(controlled,4);t8b_diag_printf("T8B_DRIVER END invalidate_memory return=void ms=%.3f\n",elapsed(start));sync_log();
 t8b_diag_printf("T8B_DRIVER READBACK unavailable: release six-symbol ABI exports no VkImage/readback; no CPU RAM hash is claimed as GPU output\n");sync_log();
 padConfigureInput(1,HidNpadStyleSet_NpadStandard);PadState pad;padInitializeDefault(&pad);auto viewer_start=ticks(),last_present=ticks();const char* reason="applet_closed";
 while(appletMainLoop()){
  padUpdate(&pad);if(padGetButtonsDown(&pad)&HidNpadButton_Plus){reason="plus";break;}
  if(elapsed(viewer_start)>=double(seconds)*1000){reason="viewer_timeout";break;}
  if(elapsed(last_present)>=250){call("present",[&]{return lift_vc_present(0,flip++);});last_present=ticks();}
  svcSleepThread(16'000'000);
 }
 t8b_diag_printf("T8B_DRIVER VIEWER_END reason=%s presents=%llu ms=%.3f\n",reason,(unsigned long long)(flip-1),elapsed(viewer_start));sync_log();backend.stop();return 0;
}
}
int main(int argc,char** argv){
 t8b_diag_init();
 std::set_terminate([]{t8b_diag_mark("T8B_DIAG TERMINATE");svcExitProcess();for(;;){}});
 int result=1;
 try{result=run(argc,argv);}
 catch(const std::exception& e){t8b_diag_printf("T8B_DRIVER FAIL %s\n",e.what());}
 catch(...){t8b_diag_mark("T8B_DRIVER FAIL unknown_exception");}
 t8b_diag_printf("T8B_DRIVER EXIT return=%d\n",result);sync_log();::_exit(result);
}
