#include "t8_dirty_scanner.h"
#include "t351_host_import_plan.h"
#include <cassert>
#include "policy.h"
#include <cstdlib>
#include <cstring>
static unsigned invalidated;
static bool invalidate(Vulkan::Rasterizer*, VAddr, u64) { ++invalidated; return true; }
static bool gpu(const void*) { return true; }
int main() {
 using namespace VideoCore; constexpr u64 M=1024*1024;
 assert(T351::NeedsStaging(4,16)); assert(!T351::NeedsStaging(16,16));
 assert(129*M>128*M && !accepts_large(4,16)); assert(accepts_large(16,16));
 void* ptr{}; assert(posix_memalign(&ptr,4096,4096)==0); memset(ptr,0,4096);
 DirtyScanner ds; ds.Bind(reinterpret_cast<Vulkan::Rasterizer*>(1),invalidate,nullptr,&ds,gpu);
 auto addr=reinterpret_cast<VAddr>(ptr);
 ds.ScanImage(1,addr,4096); assert(invalidated==1); auto a=ds.GetTotalCounters();
 for(int i=0;i<8;i++) ds.ScanImage(1,addr,4096);
 assert(ds.GetTotalCounters().bytes_hashed==a.bytes_hashed);
 static_cast<char*>(ptr)[0]=1;
 for(int i=0;i<8;i++) ds.ScanImage(1,addr,4096);
 assert(invalidated==1); ds.AdvanceFrame(); ds.ScanImage(1,addr,4096);
 assert(invalidated==2 && ds.GetTotalCounters().bytes_hashed==a.bytes_hashed+4096);
 free(ptr);
}
