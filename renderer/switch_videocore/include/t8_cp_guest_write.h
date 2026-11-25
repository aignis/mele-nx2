// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <cstdint>
#include <cstring>
#include "t8_guest_write_lease.h"
#ifdef __SWITCH__
#include "t8_guest_memory.h"
#endif
#ifdef T46_CP_TEST
extern "C" void t46_cp_before_write(uint64_t,uint64_t,const char*);
extern "C" void t46_cp_after_write(uint64_t,uint64_t,const char*);
#endif
namespace T8 {
inline uint64_t CpGuestAddress(const void* pointer) {
#ifdef __SWITCH__
 return GuestOffset(pointer);
#else
 return reinterpret_cast<uintptr_t>(pointer);
#endif
}
template<class F>void CpGuestWrite(void* destination,uint64_t size,const char* route,F&& write) {
 if(!size)return;
 const auto address=CpGuestAddress(destination);
#ifdef T46_CP_TEST
 t46_cp_before_write(address,size,route);
#endif
#ifndef T46_CP_NEGATIVE
 GuestWriteLease lease(address,size);
#endif
 write();
#ifdef T46_CP_TEST
 t46_cp_after_write(address,size,route);
#endif
}
// Cache preparation can itself read back GPU data; do it before the publication
// lease and before the CPU value, never after a freshly published label.
template<class R>void CpPrepareGuestWrite(R* rasterizer,void* destination,uint64_t size) {
 if(rasterizer && size)rasterizer->InvalidateMemory(CpGuestAddress(destination),size);
}
template<class R,class F>void CpPublishGuestWrite(R* rasterizer,void* destination,uint64_t size,const char* route,F&& write) {
#ifndef T46_LATE_INVALIDATION
 CpPrepareGuestWrite(rasterizer,destination,size);
#endif
 CpGuestWrite(destination,size,route,std::forward<F>(write));
#ifdef T46_LATE_INVALIDATION
 CpPrepareGuestWrite(rasterizer,destination,size);
#endif
}
template<class T>void CpGuestStore(T* destination,T value,const char* route) {
 CpGuestWrite(destination,sizeof(T),route,[&]{std::memcpy(destination,&value,sizeof(T));});
}
inline void CpGuestCopy(void* destination,const void* source,uint64_t size,const char* route) {
 CpGuestWrite(destination,size,route,[&]{std::memcpy(destination,source,size);});
}
}
