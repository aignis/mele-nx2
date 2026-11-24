// SPDX-License-Identifier: GPL-2.0-or-later
// Embedded once in backend.cpp. File I/O follows vmaBuildStatsString's return.
#include "t8_vma_json.h"
#ifdef T8_GC_PREVENTIVE
#include "t8_gc_request.h"
#endif
#include <atomic>
#include <cerrno>
#include <cstdio>
#include <cstring>
#include <mutex>
#include <shared_mutex>
#include <fcntl.h>
#include <unistd.h>
#ifdef __SWITCH__
#define u128 nx_u128
#include <switch.h>
#undef u128
#else
#include <time.h>
#endif
extern "C" const char *lift_session_build(void);
extern "C" const char *lift_session_run(void);
namespace T8::VmaJson {
std::shared_mutex lifetime;
std::mutex periodic_mutex,status_mutex;
VmaAllocator owner{};
int periodic_fd[2]={-1,-1},oom_fd=-1,status_fd=-1;
char build[33]{},run[33]{};
uint64_t last_tick{},periodic_count{},status_bytes{},generation{};
bool external_sync{},driver_budget{};
std::atomic<unsigned> oom_busy{};
#define JSON_FIELDS(X) X(attempted) X(completed) X(failed) X(busy) X(quota_skips) X(periodic_bytes) X(oom_bytes) X(last_build_ns) X(last_io_ns) X(last_total_ns) X(max_total_ns) X(last_bytes) X(last_errno) X(status_drops) X(owner_available) X(externally_synchronized) X(driver_budget_valid)
#define JSON_ATOMIC(name) std::atomic<uint64_t> name{};
JSON_FIELDS(JSON_ATOMIC)
#undef JSON_ATOMIC
uint64_t now() {
#ifdef __SWITCH__
 return armTicksToNs(armGetSystemTick()); // same clock and units as the runtime sampler
#else
 timespec ts{};clock_gettime(CLOCK_MONOTONIC,&ts);return uint64_t(ts.tv_sec)*1000000000ULL+uint64_t(ts.tv_nsec);
#endif
}
bool identity(char *out,const char *in){if(!in)return false;for(unsigned i=0;i<32;i++){char c=in[i];if(!((c>='0'&&c<='9')||(c>='a'&&c<='f')))return false;out[i]=c;}out[32]=0;return in[32]==0;}
ssize_t positioned_write(int fd,const char *data,size_t size,size_t offset) {
#if defined(__SWITCH__) || defined(T8_VMA_TEST_SEEK_WRITE)
 // Each preopened JSON fd has one serialized writer; libounce has no pwrite.
 const off_t position=lseek(fd,off_t(offset),SEEK_SET);
 if(position!=off_t(offset)){if(position>=0)errno=EIO;return -1;}
 return write(fd,data,size);
#else
 return pwrite(fd,data,size,off_t(offset));
#endif
}
bool write_all(int fd,const char *data,size_t size,bool positioned,size_t offset=0){
 unsigned interrupted=0;while(size){ssize_t n=positioned?positioned_write(fd,data,size,offset):write(fd,data,size);if(n<0&&errno==EINTR&&interrupted++<16)continue;if(n<=0){if(!n)errno=EIO;return false;}data+=n;size-=size_t(n);offset+=size_t(n);}return true;
}
bool sync(int fd){for(unsigned i=0;i<16;i++){if(!fsync(fd))return true;if(errno!=EINTR)return false;}return false;}
void note(const char *phase,const char *event,uint64_t tick,int code,uint64_t bytes=0,uint64_t build_ns=0,uint64_t io_ns=0){
 std::unique_lock lock(status_mutex,std::try_to_lock);if(!lock.owns_lock()){status_drops++;return;}
 char text[512];int n=snprintf(text,sizeof text,"T8_VMA_JSON build=%s run=%s tick_ns=%llu phase=%s event=%s errno=%d bytes=%llu build_ns=%llu io_ns=%llu driver_budget_valid=%u\n",build,run,(unsigned long long)tick,phase,event,code,(unsigned long long)bytes,(unsigned long long)build_ns,(unsigned long long)io_ns,unsigned(driver_budget));
 if(n<=0||size_t(n)>=sizeof text||status_fd<0||status_bytes+size_t(n)>65536){status_drops++;return;}
 status_bytes+=size_t(n);if(!write_all(status_fd,text,size_t(n),false)||!sync(status_fd)){last_errno=errno?errno:EIO;status_drops++;}
}
void close_files(){for(auto &fd:periodic_fd){if(fd>=0&&close(fd)!=0)last_errno=errno;fd=-1;}if(oom_fd>=0&&close(oom_fd)!=0)last_errno=errno;if(status_fd>=0&&close(status_fd)!=0)last_errno=errno;oom_fd=status_fd=-1;}
int open_file(const char *directory,const char *suffix){
 char path[320];int n=snprintf(path,sizeof path,"%s/t8-vma-%s-c%llu-%s",directory,run,(unsigned long long)generation,suffix);if(n<=0||size_t(n)>=sizeof path){errno=ENAMETOOLONG;return -1;}return open(path,O_WRONLY|O_CREAT|O_EXCL,0666);
}
struct Measure {
 uint64_t start=now();
 ~Measure(){uint64_t elapsed=now()-start;last_total_ns=elapsed;uint64_t peak=max_total_ns.load();while(peak<elapsed&&!max_total_ns.compare_exchange_weak(peak,elapsed)){} }
};
int dump(VmaAllocator allocator,bool fatal,uint64_t tick,uint64_t requested,VkResult result){
 Measure measurement;
 last_build_ns=0;last_io_ns=0;last_bytes=0;const char *phase=fatal?"oom":"periodic";attempted++;
 int destination=fatal?oom_fd:periodic_fd[periodic_count%2];
 if(destination<0){failed++;last_errno=EBADF;note(phase,"destination",tick,EBADF);return -1;}
 // Durable preamble survives even a hard abort in third-party serialization.
 note(phase,"begin",tick,0);
 const uint64_t build_start=now();char *json=nullptr;uint64_t built=0;
 try{vmaBuildStatsString(allocator,&json,VK_TRUE);built=now();}catch(...){built=now();}
 last_build_ns=built-build_start;
 struct Release {VmaAllocator allocator;char *&text;~Release(){if(text)vmaFreeStatsString(allocator,text);}} release{allocator,json};
 if(!json){failed++;last_errno=ENOMEM;note(phase,"build_failed",tick,ENOMEM,0,built-build_start);return -1;}
 size_t size=strnlen(json,LIFT_VMA_JSON_MAX_BYTES);size_t brace=0;while(brace<size&&(json[brace]==' '||json[brace]=='\n'||json[brace]=='\r'||json[brace]=='\t'))brace++;
 if(size>=LIFT_VMA_JSON_MAX_BYTES||brace==size||json[brace]!='{'){failed++;last_errno=EFBIG;note(phase,"oversize_or_invalid",tick,EFBIG,size,built-build_start);return -1;}
 uint64_t request_id=0,request_submit=0,request_bytes=0,request_sources=0,source_live_bytes=0;
#ifdef T8_GC_PREVENTIVE
 if(fatal)if(const auto *context=T8::GcTrace::current_context()) {
  request_id=context->request.request;request_submit=context->submit;
  request_bytes=context->request.requested;request_sources=context->request.sources;
  for(uint32_t i=0;i<context->request.sources;i++) {
   const auto source=context->source(context->data,i);
   if(source_live_bytes>UINT64_MAX-source.size){source_live_bytes=UINT64_MAX;break;}
   source_live_bytes+=source.size;
  }
 }
#endif
 char prefix[1024];int n=snprintf(prefix,sizeof prefix,"{\n\"ME1Telemetry\":{\"schema\":1,\"build\":\"%s\",\"run\":\"%s\",\"tick_ns\":%llu,\"phase\":\"%s\",\"requested_bytes\":%llu,\"vk_result\":%d,\"driver_budget_valid\":%s,\"vma_owned_only\":true,\"build_ns\":%llu,\"request_id\":%llu,\"request_submit\":%llu,\"request_original_bytes\":%llu,\"request_sources\":%llu,\"request_source_live_bytes\":%llu},",build,run,(unsigned long long)tick,phase,(unsigned long long)requested,int(result),driver_budget?"true":"false",(unsigned long long)(built-build_start),(unsigned long long)request_id,(unsigned long long)request_submit,(unsigned long long)request_bytes,(unsigned long long)request_sources,(unsigned long long)source_live_bytes);
 const size_t body=size-brace-1;const size_t total=n>0?size_t(n)+body:SIZE_MAX;
 if(n<=0||size_t(n)>=sizeof prefix||total>LIFT_VMA_JSON_MAX_BYTES||(!fatal&&periodic_bytes.load()+total>LIFT_VMA_JSON_PERIODIC_BUDGET)){
  quota_skips++;note(phase,"quota",tick,EFBIG,total,built-build_start);return -3;
 }
 const uint64_t io_start=now();
 bool ok=write_all(destination,prefix,size_t(n),true)&&write_all(destination,json+brace+1,body,true,size_t(n));
 int code=ok?0:(errno?errno:EIO);
 if(ok&&ftruncate(destination,off_t(total))){ok=false;code=errno;}
 // Sync even after a partial write so its failure is explicit, never valid JSON.
 if(!sync(destination)){ok=false;code=errno?errno:EIO;}
 const uint64_t end=now();last_io_ns=end-io_start;last_bytes=total;
 if(fatal)oom_bytes=total;else{periodic_bytes+=total;periodic_count++;}
 if(!ok){failed++;last_errno=code;note(phase,"write_or_sync_failed",tick,code,total,built-build_start,end-io_start);return -1;}
 completed++;note(phase,"complete",tick,0,total,built-build_start,end-io_start);return 1;
}
}
extern "C" void t8_vma_json_init(VmaAllocator allocator,int budget,VmaAllocatorCreateFlags flags,const char *directory){
 using namespace T8::VmaJson;std::unique_lock guard(lifetime);owner=nullptr;owner_available=0;close_files();
 external_sync=(flags&VMA_ALLOCATOR_CREATE_EXTERNALLY_SYNCHRONIZED_BIT)!=0;externally_synchronized=external_sync;
 driver_budget=budget&&(flags&VMA_ALLOCATOR_CREATE_EXT_MEMORY_BUDGET_BIT);driver_budget_valid=driver_budget;
 if(!allocator||!directory||!identity(build,lift_session_build())||!identity(run,lift_session_run())){last_errno=EINVAL;return;}
 generation++;
 status_fd=open_file(directory,"status.log");periodic_fd[0]=open_file(directory,"periodic-0.json");periodic_fd[1]=open_file(directory,"periodic-1.json");oom_fd=open_file(directory,"oom.json");
 if(status_fd<0||periodic_fd[0]<0||periodic_fd[1]<0||oom_fd<0){last_errno=errno?errno:EIO;note("init","open_failed",now(),int(last_errno.load()));}
 owner=allocator;owner_available=1;last_tick=now();note("init","ready",now(),0);
}
extern "C" void t8_vma_json_detach(VmaAllocator allocator){
 using namespace T8::VmaJson;std::unique_lock guard(lifetime);if(owner!=allocator)return;owner=nullptr;owner_available=0;close_files();
}
extern "C" int lift_vma_json_sample(uint64_t tick){
 using namespace T8::VmaJson;std::shared_lock lease(lifetime,std::try_to_lock);if(!lease.owns_lock()){busy++;return -2;}if(!owner)return 0;
 // An externally synchronized VMA allocator cannot be read by this OS sampler.
 if(external_sync)return 0;
 std::unique_lock serial(periodic_mutex,std::try_to_lock);if(!serial.owns_lock()){busy++;return -2;}
 if(tick<last_tick||tick-last_tick<LIFT_VMA_JSON_INTERVAL_NS)return 0;last_tick=tick;
 if(periodic_count>=LIFT_VMA_JSON_MAX_PERIODIC||periodic_bytes>=LIFT_VMA_JSON_PERIODIC_BUDGET){quota_skips++;return -3;}
 return dump(owner,false,tick,0,VK_SUCCESS);
}
extern "C" int t8_vma_json_oom(VmaAllocator allocator,uint64_t requested,VkResult result){
 using namespace T8::VmaJson;std::shared_lock lease(lifetime,std::try_to_lock);if(!lease.owns_lock()){busy++;return -2;}if(!owner||owner!=allocator)return 0;
 if(oom_busy.exchange(1)){busy++;return -2;}return dump(owner,true,now(),requested,result);
}
extern "C" void lift_vma_json_snapshot(LiftVmaJsonStatus *out){
 if(!out)return;using namespace T8::VmaJson;
#define JSON_COPY(name) out->name=name.load(std::memory_order_relaxed);
 JSON_FIELDS(JSON_COPY)
#undef JSON_COPY
}
#undef JSON_FIELDS
