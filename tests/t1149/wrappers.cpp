#include "hooks.h"
#include <cassert>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <chrono>
static unsigned sent;
extern "C" uint32_t nvIoctl3(uint32_t,uint32_t,void*,void*,size_t){++sent;return 0;}
extern "C" uint32_t __wrap_nvIoctl3(uint32_t,uint32_t,void*,void*,size_t);
extern "C" int slm_t1149_before_ioctl2(uint32_t,uint32_t,const void*,const void*,size_t);
extern "C" int slm_t1149_before_ioctl(uint32_t);
int main(int argc,char** argv){
 assert(argc==2);
 if(!strcmp(argv[1],"budget")){SlmHooks::Start();void* p=malloc(SlmHooks::Limit);assert(!p&&!SlmHooks::Good());assert(!slm_t1149_before_ioctl(0xc018481b));assert(!slm_t1149_before_ioctl2(1,0xc018481b,nullptr,nullptr,0));assert(__wrap_nvIoctl3(1,0xc018481b,nullptr,nullptr,0)!=0&&sent==0);}
 else if(!strcmp(argv[1],"alloc")){SlmHooks::Start();void* p=calloc(8,32);assert(p);p=realloc(p,512);assert(p);free(p);assert(SlmHooks::Read().live==4*1024*1024);p=aligned_alloc(4096,4096);assert(p);free(p);assert(SlmHooks::Good()&&SlmHooks::Read().live==4*1024*1024);}
 else{
   volatile uintptr_t sink=0;auto loop=[&](){auto a=std::chrono::steady_clock::now();for(unsigned i=0;i<1000;++i){void* p=malloc(64);assert(p);sink^=(uintptr_t)p;free(p);}return std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-a).count();};
   auto off=loop();SlmHooks::Start();auto on=loop();SlmHooks::Stop();assert(SlmHooks::Good());printf("host_hook_bench off_ns=%lld on_ns=%lld delta_ns_per_pair=%.1f sink=%llu\n",(long long)off,(long long)on,double(on-off)/1000,(unsigned long long)sink);
 }
 SlmHooks::Stop();puts("PASS wrappers");
}
