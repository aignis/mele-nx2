#include "backend_fixture.h"
#include <cstring>
extern "C" {
#include "lift_videocore_bridge.h"
}
#include "lift_render_job.h"
Context* fixture=nullptr;
static std::vector<uint8_t> guest(32u<<20);
static unsigned allocated=0,released=0,copies=0;static bool fail_malloc=false;
extern "C" void* bridge_test_malloc(size_t n){if(fail_malloc)return nullptr;auto p=malloc(n);if(p)++allocated;return p;}
extern "C" void bridge_test_free(void* p){if(p)++released;free(p);}
extern "C" void* bridge_test_memcpy(void* d,const void* s,size_t n){
 auto p=reinterpret_cast<uintptr_t>(s),begin=reinterpret_cast<uintptr_t>(guest.data());
 if(p>=begin+0x400000 && p<begin+guest.size())++copies;
 return memcpy(d,s,n);
}
extern "C" int lift_vc_init(void*,uint32_t,uint32_t,void*,size_t){return 0;}
extern "C" void lift_vc_shutdown(){fixture->pending.Wait(*fixture->gpu);}
extern "C" int lift_vc_present(uint32_t,uint64_t){fixture->pending.Wait(*fixture->gpu);return 0;}
extern "C" void lift_render_set_sink(LiftRenderSink,void*){}
extern "C" void lift_render_set_guest(const uint8_t*,uint64_t){}
static void put32(size_t p,u32 v){memcpy(guest.data()+p,&v,4);}
static void put64(size_t p,u64 v){memcpy(guest.data()+p,&v,8);}
static int capture(unsigned count=1,u32 bytes=4){
 for(unsigned i=0;i<count;++i){put64(0x100+8*i,0x500000+16*i);put32(0x200+4*i,bytes);put64(0x300+8*i,0);put32(0x400+4*i,0);}
 u64 a[16]{};a[5]=count;a[4]=0x100;a[3]=0x200;a[2]=0x300;a[10]=0x400;
 return lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",a,guest.data(),guest.size());
}
int main(){
 {Context c;fixture=&c;assert(!lift_vc_bridge_start(nullptr,1,1,guest.data(),guest.size()));
  put32(0x500000,11);assert(capture()==1);put32(0x500000,22);assert(capture()==1);
  assert(c.engine.waits==0&&c.pending.Size()==2&&allocated==2&&released==0&&copies==2);
  put32(0x500000,99);c.engine.Step();c.engine.Step();c.pending.Retire(c.engine);
  assert(c.pending.Size()==1&&released==1&&c.engine.consumed[0][0]==11);
  c.pending.Wait(c.engine);assert(released==2&&c.engine.consumed[2][0]==22);
  // Capture allocation failure is prepublication, does not fault or consume budget.
  fail_malloc=true;assert(capture()==-1);fail_malloc=false;assert(!c.faulted&&c.pending.empty());
  assert(capture()==1);lift_vc_bridge_stop();assert(c.pending.empty());
 }
 {Context c;fixture=&c;assert(!lift_vc_bridge_start(nullptr,1,1,guest.data(),guest.size()));
  unsigned before=copies;
  // 4 x (four legal 0x3ffffc-byte DCBs) remain below 64 MiB. No wait with cupo.
  for(int i=0;i<4;++i)assert(capture(4,0x3ffffc)==1);
  assert(c.engine.waits==0&&c.pending.Size()==4&&c.pending.Bytes()<=T2004::MaxQueuedBytes);
  assert(capture()==1&&c.engine.waits==1&&c.pending.Size()==4);
  assert(copies==before+17);lift_vc_bridge_stop();
 }
 {Context c;fixture=&c;assert(!lift_vc_bridge_start(nullptr,1,1,guest.data(),guest.size()));
  unsigned before=released;c.engine.fail_after=1;assert(capture(2)==-1);
  assert(c.faulted&&c.pending.Size()==1&&released==before&&c.engine.work.size()==1);
  try{c.pending.Wait(c.engine);assert(false);}catch(const std::runtime_error&){}
  assert(released==before);c.engine.Stop(); // shutdown retains until all consumers are gone
  // Reset bridge without attempting a successful drain of a ticketless partial batch.
  fixture=nullptr;
 }
 // DeviceLost cannot retire an owner whose marker/flush did not complete.
 {Context c;fixture=&c;u32 words=77;LiftVcSpan d{0x500000,&words,1};
  assert(lift_vc_submit_gfx(&d,1,nullptr,0)==0);words=99;c.engine.device_lost=true;
  try{c.pending.Wait(c.engine);assert(false);}catch(const std::runtime_error&){}
  assert(!c.pending.empty());c.engine.Stop();
 }
 assert(allocated==released);
 puts("PASS real bridge/backend: one copy, source mutation, two stopped-CP batches, independent retirement, aggregate cap, capture OOM, partial publication and DeviceLost retention");
}

extern "C" void lift_joint_admit(uint64_t) {} // Standalone queue fixture; joint recorder tested in T3306.

extern "C" int lift_vc_present_flip(uint32_t index,uint64_t arg,const LiftVcFlip*,LiftVcFlipDone){return lift_vc_present(index,arg);}
