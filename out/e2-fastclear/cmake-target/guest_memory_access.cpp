#include "core/memory.h"
#include <stdexcept>
namespace Core {
namespace { GuestMemoryAccess external_access; }
void SetGuestMemoryAccess(GuestMemoryAccess a) { if ((a.read==nullptr)!=(a.write==nullptr) || (a.read==nullptr)!=(a.valid==nullptr)) throw std::runtime_error("incomplete callbacks"); external_access=a; }
bool HasGuestMemoryAccess() { return external_access.read!=nullptr; }
bool IsExternalGuestMapping(u64 a,u64 n) { return external_access.valid && external_access.valid(external_access.context,a,n); }
const GuestMemoryAccess& GetGuestMemoryAccess() { return external_access; }
}
