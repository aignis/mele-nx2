#include "fastclear_memory.h"
#include "core/memory.h"
#include <cstdio>
#include <cstdlib>
#define CHECK(case_name, condition) do { if (!(condition)) { std::fprintf(stderr,"FAIL case=%s condition=%s\n",case_name,#condition); return 1; } } while (0)
int main(int argc, char**) {
 FastClearBridge b; FastClearBridge::active=&b;
 Core::SetGuestMemoryAccess({&b,FastClearBridge::read,FastClearBridge::write,FastClearBridge::valid});
 CHECK("installed", Core::HasGuestMemoryAccess());
 CHECK("mapped_rt",Core::IsExternalGuestMapping(b.rt,4));
 CHECK("unmapped_before_rt",!Core::IsExternalGuestMapping(b.rt-4,4));
 b.protect(b.rt,4096); bool rejected=false;
 try { b.protect(0x1000,4096); } catch(const std::runtime_error&) { rejected=true; }
 CHECK("protect_outside",rejected); CHECK("negative_control",argc==1);
 Core::SetGuestMemoryAccess({}); CHECK("reset", !Core::HasGuestMemoryAccess());
 bool incomplete=false; try { Core::SetGuestMemoryAccess({&b,FastClearBridge::read,nullptr,FastClearBridge::valid}); } catch(const std::runtime_error&) { incomplete=true; }
 CHECK("incomplete",incomplete); CHECK("still_reset",!Core::HasGuestMemoryAccess()); FastClearBridge::active=nullptr;
 std::puts("CORE_BRIDGE_SCOPE_PASS"); return 0;
}
