#include "backend_fixture.h"
extern "C" {
#include "lift_videocore_bridge.h"
#include "lift_render_job.h"
}
#include <cassert>
#include <pthread.h>
#include <cstdlib>
#include <iostream>
#include <cstring>
static pthread_t producer;
static unsigned expected_drains,worker_free_checks,presents,init_calls,shutdown_calls,registrations,invalidations;
extern "C" void bridge_test_free(void* p){if(p && !pthread_equal(producer,pthread_self())){assert(records.size()==expected_drains);++worker_free_checks;}std::free(p);}
// Explicit host-only boundaries: only submit is the actual production entry body.
extern "C" int lift_vc_init(void*,uint32_t,uint32_t,void*,size_t){++init_calls;return 0;}
extern "C" int lift_vc_register_buffers(uint32_t,uint32_t,const uint64_t*,const LiftVcBufferAttr*){++registrations;return 0;}
extern "C" int lift_vc_present(uint32_t index,uint64_t arg){assert(index==2 && arg==99);++presents;return 0;}
extern "C" void lift_vc_invalidate_memory(uint64_t,size_t){++invalidations;}
extern "C" void lift_vc_shutdown(){++shutdown_calls;}
static std::vector<uint8_t> guest(0x800000);
static void put64(size_t a,uint64_t v){memcpy(guest.data()+a,&v,8);}
static void put32(size_t a,uint32_t v){memcpy(guest.data()+a,&v,4);}
static void setup(){std::fill(guest.begin(),guest.end(),0);records.clear();events.clear();errors.clear();presents=0;worker_free_checks=0;during_submit={};fail_drain=false;
 for(u32 i=0;i<16;++i){put64(0x100+8*i,0x500000+4*i);put32(0x200+4*i,4);put64(0x300+8*i,0x600000+4*i);put32(0x400+4*i,4);put32(0x500000+4*i,11+i);put32(0x600000+4*i,101+i);}}
static void start(){assert(lift_vc_bridge_start(nullptr,1920,1080,guest.data(),guest.size())==0);lift_vc_bridge_attach(guest.data(),guest.size());}
static int capture(u32 count,u32 offset=0,uint64_t ca=0x300,uint64_t cs=0x400,bool work=false){uint64_t a[16]={};if(work){a[4]=count;a[3]=0x100+8*offset;a[2]=0x200+4*offset;a[10]=ca?ca+8*offset:0;a[11]=cs?cs+4*offset:0;}else{a[5]=count;a[4]=0x100+8*offset;a[3]=0x200+4*offset;a[2]=ca?ca+8*offset:0;a[10]=cs?cs+4*offset:0;}return lift_vc_bridge_capture_submit(work?"sceGnmSubmitCommandBuffersForWorkload":"sceGnmSubmitCommandBuffers",a,guest.data(),guest.size());}
static void finish(u32 drains,u32 frames){expected_drains=drains;lift_render_flip(2,99);lift_vc_bridge_stop();assert(records.size()==drains && presents==frames && errors.empty());if(drains)assert(worker_free_checks>0);}
int main(){producer=pthread_self();
 setup();put32(0x400,0);put32(0x408,0);start();assert(capture(2)==1);assert(capture(1,2,0x300,0x400,true)==1);
 // Stage snapshots must survive producer guest mutation before enqueue and free.
 memset(guest.data()+0x500000,0,12);memset(guest.data()+0x600000,0,12);finish(3,1);
 assert(records[0].dcb[0]==11 && records[1].dcb[0]==12 && records[2].dcb[0]==13);
 assert(records[0].ccb.empty() && records[1].ccb==std::vector<u32>{102} && records[2].ccb.empty());
 assert((events==std::vector<std::string>{"submit","drain","submit","drain","submit","drain"}));
 setup();start();assert(capture(3,0,0,0)==1);finish(3,1);for(auto& r:records)assert(r.ccb.empty());
 setup();start();assert(capture(3,0,0x300,0)==1);finish(3,1);for(auto& r:records)assert(r.ccb.empty());
 setup();put32(0x400,0);put32(0x404,0);put32(0x408,0);start();assert(capture(3,0,0,0x400)==1);finish(3,1);
 setup();put64(0x100,0x500001);put32(0x500001,1234);start();assert(capture(1,0,0,0)==1);finish(1,1);assert(records[0].dcb[0]==1234);
 setup();start();assert(capture(0)==1);finish(0,1);assert(events.empty());
 setup();put32(0x204,0);start();assert(capture(3)==-1);finish(0,0);assert(events.empty());
 setup();start();assert(capture(1)==1);assert(capture(1,1,0,0x400)==-1);finish(0,0);assert(events.empty());
 setup();start();assert(capture(17)==-1);finish(0,0);
 setup();start();for(u32 i=0;i<16;++i)assert(capture(16,0,0,0)==1);assert(capture(1,0,0,0)==-1);finish(0,0);
 setup();for(u32 i=0;i<5;++i){put64(0x100+8*i,0x400000);put32(0x200+4*i,i==4?20:0x3ffffc);}start();assert(capture(5,0,0,0)==-1);finish(0,0);
 uint64_t addr=0x500000;LiftVcBufferAttr attr{};assert(lift_vc_register_buffers(0,1,&addr,&attr)==0);lift_vc_invalidate_memory(addr,4);
 assert(init_calls==shutdown_calls && registrations==1 && invalidations==1);
 std::cout<<"JOINT_PAIR_PASS zero-frame, original indices, accumulated submits, nonnull empty CCB, snapshots, limits, worker frees after drain\n";
}
