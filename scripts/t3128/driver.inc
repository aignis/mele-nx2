extern "C" {
#include "lift_videocore_bridge.h"
uint8_t *guest;
uint64_t lift_videoout_test_tsc(void){return 123;}
uint64_t hle_dispatch(const char*,const uint64_t*){return 0x100000;}
int me1_gnm_dispatch(const char*,const uint64_t*,uint64_t*r){*r=0;return 1;}
void me1_yield(){}
int lift_videoout_dispatch(const char*,const uint64_t*,uint64_t*);
int lift_videoout_label_pending(uint64_t);
}
std::atomic<unsigned> events{};
std::atomic<unsigned> label_zeros{},label_ones{};
std::vector<std::pair<uint64_t,uint64_t>> publications;
std::vector<uint64_t> event_args;
extern "C" void lift_videoout_test_label_write(int i,uint64_t v){if(i==0){if(v)++label_ones;else ++label_zeros;}}
extern "C" void lift_videoout_test_flip_complete(const LiftVcFlip* f,uint64_t ticket){
 publications.emplace_back(f->sequence,ticket);
 printf("TRACE tid=%llu role=vc-api publication seq=%llu ticket=%llu label_clears=%u\n",(unsigned long long)tid(),(unsigned long long)f->sequence,(unsigned long long)ticket,label_zeros.load());
}
extern "C" void lift_equeue_trigger_flip(int32_t h,uint64_t a){assert(h==1);event_args.push_back(a);events.fetch_add(1,std::memory_order_release);}
extern "C" int lift_vc_init(void*,uint32_t,uint32_t,void*,size_t){reset();context->gpu->rasterizer=&context->raster;return 0;}
extern "C" void lift_vc_shutdown(){context.reset();}
extern "C" int lift_vc_register_buffers(uint32_t,uint32_t,const uint64_t*,const LiftVcBufferAttr*){return 0;}
static void put32(unsigned a,uint32_t v){memcpy(guest+a,&v,4);}
static void put64(unsigned a,uint64_t v){memcpy(guest+a,&v,8);}
static uint64_t get64(unsigned a){return __atomic_load_n(reinterpret_cast<uint64_t*>(guest+a),__ATOMIC_ACQUIRE);}
static uint64_t call(const char*n,uint64_t di=0,uint64_t si=0,uint64_t dx=0,uint64_t cx=0,uint64_t r8=0){
 uint64_t a[38]{},r=0;a[5]=di;a[4]=si;a[3]=dx;a[2]=cx;a[10]=r8;assert(lift_videoout_dispatch(n,a,&r));return r;
}
static uint64_t labels;
static void open_port(){
 assert(call("sceVideoOutOpen")==1);put32(0x100c,1920);put32(0x1010,1080);put32(0x1014,1920);put64(0x2000,0x400000);
 assert(!call("sceVideoOutRegisterBuffers",1,0,0x2000,1,0x1000));assert(call("sceVideoOutGetBufferLabelAddress",1,0x3000)==16);labels=get64(0x3000);
}
static int submit(){
 put64(0x100,0x500000);put32(0x200,16);put64(0x300,0);put32(0x400,0);
 uint64_t a[38]{};a[5]=1;a[4]=0x100;a[3]=0x200;a[2]=0x300;a[10]=0x400;
 return lift_vc_bridge_capture_submit("sceGnmSubmitCommandBuffers",a,guest,64u<<20);
}
static void marker(uint32_t data){put32(0x500000,0xc0021000);put32(0x500004,0x68750001);put32(0x500008,data);put32(0x50000c,0);}
static void start(){assert(!lift_vc_bridge_start((void*)1,1920,1080,guest,64u<<20));lift_vc_bridge_attach(guest,64u<<20);open_port();}
static void stop(){assert(!call("sceVideoOutClose",1));lift_vc_bridge_stop();}
int main(){
 setbuf(stdout,nullptr);
 guest=static_cast<uint8_t*>(calloc(1,64u<<20));assert(guest);start();markers.clear();events=0;event_args.clear();label_zeros=0;label_ones=0;
 marker(0x31303041);assert(submit()==1);until([]{return probes.load()>0;});
 assert(!call("sceVideoOutSubmitFlip",1,0,0,101));assert(get64(labels)==1 && events==0);
 // Same guest command address is overwritten while the real CP worker is gated.
 marker(0x32303041);assert(submit()==1);assert(!call("sceVideoOutSubmitFlip",1,0,0,102));
 marker(0x39393958);assert(events==0 && markers.empty() && probes>0 && !context->gpu->IsSubmitComplete(1));
 printf("TRACE tid=%llu role=principal frame=2 CP_ticket=1 complete=0 guest_overwritten=X999 events=0 label=1\n",(unsigned long long)tid());
 gate=true;until([]{return events.load(std::memory_order_acquire)==1;});
 assert(get64(labels)==1 && label_zeros==0);puts("TRACE first_flip events=1 label=1 second_slot_obligation=retained");
 allow_second=true;drain();assert(events==2 && (event_args==std::vector<uint64_t>{101,102}));assert(get64(labels)==0);
 assert((markers==std::vector<std::string>{"A001","A002"}));assert(context->gpu->IsSubmitComplete(2));
 assert((publications==std::vector<std::pair<uint64_t,uint64_t>>{{1,1},{2,2}}));assert(label_zeros==1 && label_ones==2);
 puts("PASS real runtime capture/FIFO/CP Nop consumption: A001/A002 intact; two ordered unique events; labels retained then released; tickets 1/2 complete");stop();
 for(unsigned mode=0;mode<3;++mode){
  const bool external=mode==1;
  start();markers.clear();
  if(external){
   // Actual AcquireMem establishes producer_seen, then a later inline marker
   // must preserve the CP wait even though its own bytes contain no addresses.
   put32(0x500000,0xc0025800);put32(0x500004,0);put32(0x500008,0);put32(0x50000c,0);
   auto prime=std::async(std::launch::async,[]{return submit();});until([]{return probes.load()>0;});
   gate=true;assert(prime.get()==1);drain();assert(T2538::producer_seen.load());gate=false;
   marker(0x33303041);
  }
  else {put32(0x500000,mode==2?0xc0025800:0xc0022800);put32(0x500004,0);put32(0x500008,0);put32(0x50000c,0);}
  auto waiting=std::async(std::launch::async,[]{return submit();});until([]{return probes.load()>0;});
  assert(waiting.wait_for(40ms)==std::future_status::timeout);
  printf("TRACE tid=%llu role=principal unprotected=%s CP=stopped producer_returned=0\n",(unsigned long long)tid(),external?"external-live":mode==2?"AcquireMem":"unknown-direct");
  gate=true;assert(waiting.get()==1);drain();assert(context->gpu->IsSubmitComplete(external?2:1));
  if(external)assert((markers==std::vector<std::string>{"A003"}));
  puts("PASS unprotected submission waits effectively until CP completion");
  hold_output=true;output_entered=false;
  auto present=std::async(std::launch::async,[mode]{return call("sceVideoOutSubmitFlip",1,0,0,201+mode);});
  until([]{return output_entered.load();});assert(present.wait_for(40ms)==std::future_status::timeout);
  printf("TRACE tid=%llu role=principal unprotected_present=%u output=held producer_returned=0\n",(unsigned long long)tid(),mode);
  hold_output=false;assert(present.get()==0);drain();
  puts("PASS unprotected present preserves original wait through output consumption");stop();
 }
 // An unknown indirect destination must not be dereferenced at API admission.
 // Its original guest lifetime is protected by the synchronous CP wait instead.
 uint32_t unresolved[]={0xc0023f00,0xdead0000,0,4};LiftVcSpan span{0x500000,unresolved,4};
 auto captured=CapturedSubmit::Capture(&span,1,nullptr,0,T2004::CaptureCopy,T2004::ReleaseCopy,nullptr);
 assert(captured.live_indirect && T2538::registry.edges.empty());
 puts("PASS unresolved indirect classified synchronous without speculative guest dereference");
 free(guest);
}
