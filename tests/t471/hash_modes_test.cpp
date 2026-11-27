#include "t8_dirty_scanner.h"
#include <cassert>
alignas(4096) static unsigned char pages[8192]{};
int main(){
 VideoCore::DirtyScanner scanner;
 scanner.Bind(reinterpret_cast<Vulkan::Rasterizer*>(1),[](auto*,VAddr,u64){return true;},nullptr,reinterpret_cast<void*>(1),[](const void*){return true;});
 auto addr=reinterpret_cast<VAddr>(pages);
 t8_diag_reset();t8_diag_set(T8_DIAG_HASH,T8_HASH_SCOPED);scanner.ScanImage(1,addr,4096);auto c=scanner.GetTotalCounters();scanner.ScanImage(1,addr,4096);assert(scanner.GetTotalCounters().bytes_hashed==c.bytes_hashed);
 t8_diag_set(T8_DIAG_HASH,T8_HASH_FULL);scanner.ScanImage(1,addr,4096);scanner.ScanImage(1,addr,4096);assert(scanner.GetTotalCounters().bytes_hashed==c.bytes_hashed+8192);
 t8_diag_set(T8_DIAG_HASH,T8_HASH_OFF);c=scanner.GetTotalCounters();scanner.ScanImage(2,addr+4096,4096);assert(scanner.GetTotalCounters().bytes_hashed==c.bytes_hashed);
 t8_diag_set(T8_DIAG_HASH,T8_HASH_SAMPLED);T8::Diag::frame=1;scanner.ScanImage(2,addr+4096,4096);assert(scanner.GetTotalCounters().bytes_hashed==c.bytes_hashed);T8::Diag::frame=4;scanner.ScanImage(2,addr+4096,4096);assert(scanner.GetTotalCounters().bytes_hashed==c.bytes_hashed+4096);
 t8_diag_set(T8_DIAG_HASH,T8_HASH_SCOPED);c=scanner.GetTotalCounters();scanner.ScanImage(2,addr+4096,4096);assert(scanner.GetTotalCounters().bytes_hashed==c.bytes_hashed+4096);
 t8_diag_set(T8_DIAG_HASH,T8_HASH_TRACKED);c=scanner.GetTotalCounters();scanner.AdvanceFrame();scanner.ScanImage(3,addr,8192);
 assert(scanner.GetTotalCounters().bytes_hashed==c.bytes_hashed+8192); // high host VA: conservative fallback
 puts("T498_FIVE_HASH_MODES_BEHAVIOR_PASS");
}
