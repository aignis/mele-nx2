#include "t8_dirty_scanner.h"
#include "t992_import_rescan.h"
#include <cassert>
#include <cstdlib>
#include <cstring>
static uint64_t base; static unsigned calls,finishes; static bool finished;
static bool invalidate(Vulkan::Rasterizer*,VAddr a,u64){assert(a!=base && a!=base+2*4096 && a!=base+5*4096);++calls;return true;}
static bool gpu_thread(const void*){return true;}
static bool image(Vulkan::Rasterizer*,VAddr a,u64){return a==base+2*4096;}
int main(){
 using VideoCore::DirtyScanner;
 void* data{};assert(posix_memalign(&data,4096,6*4096)==0);memset(data,0,6*4096);base=(uintptr_t)data;
 DirtyScanner ds;ds.Bind(reinterpret_cast<Vulkan::Rasterizer*>(1),invalidate,nullptr,&ds,gpu_thread,image);
 assert(T8::Diag::Get(T8_DIAG_HASH)==T8_HASH_FULL);
 auto run=[&]{finished=false;auto gen=ds.CurrentGen();
 T992::BeforeQueueFlush(&ds,base+7,6*4096-14,[&]{finished=true;++finishes;assert(ds.CurrentGen()==gen);},
 [&](uint64_t a,uint64_t n){assert(finished && ds.CurrentGen()==gen+1 && n==4096 && a%4096==0);return a==base || a==base+5*4096;});};
 run();
 if constexpr (!T992_IMPORT_RESCAN){assert(calls==0 && finishes==0 && T400::scan_initial==0);free(data);return 0;}
 assert(finishes==1 && calls==3 && T400::scan_initial==3 && T400::scan_changed==0);
 assert(ds.GetTotalCounters().bytes_hashed==3*4096);
 memset(data,1,6*4096); // includes CPU writes to GPU-owned pages, which must stay unhashed
 run();assert(finishes==2 && calls==6 && T400::scan_changed==3 && T400::scan_initial==3);
 run();assert(calls==6 && T400::scan_changed==3); // identical content, fresh generation
 T8::Diag::options[T8_DIAG_HASH]=T8_HASH_TRACKED;run();assert(finishes==3 && calls==6);
 T8::Diag::options[T8_DIAG_HASH]=T8_HASH_FULL;
 T992::BeforeQueueFlush(&ds,UINT64_MAX-1,5,[]{assert(false);},[](auto,auto){assert(false);return false;});
 T992::BeforeQueueFlush(&ds,base,0,[]{assert(false);},[](auto,auto){assert(false);return false;});
 free(data);
}
