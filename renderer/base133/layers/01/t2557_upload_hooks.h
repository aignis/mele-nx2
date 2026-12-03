// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "t2552_consume_hooks.h"
namespace T2557 {
// R0_READ_VERSION route 3 extends the proposed local ABI for byte uploads:
// count is BYTES (PM4 routes 0/1/2 count dwords). words is opaque byte storage;
// it may be unaligned and MUST NOT be dereferenced as uint32_t by the adapter.
// key identifies the destination Buffer, guest_va the exact copied range.
// source=NULL inherits the active CP ENTER source/ticket on this thread.
// Outside active ENTER, the adapter must mark this read unbound/partial.
// Call occurs after CopySparseMemory and before any dirty-scanner callback:
// guest writes during/after that copy cannot change the staged version observed.
// A concurrent guest writer can still produce a torn input during CopySparseMemory;
// the hook attests only the resulting staging bytes, not an atomic guest snapshot.
// Sink must serialize/copy synchronously; staging ownership is unchanged: ring
// Commit/timeline or temporary Buffer retirement keeps upload alive for Vulkan.
// No capture of GPU writes, direct imports, cached hits or image->buffer copies.
// This records CPU staging consumption, NOT execution/completion of GPU transfer.
inline void Upload(const void* buffer,uint64_t va,const void* bytes,size_t n) noexcept {
 T2552::Event(R0_READ_VERSION,nullptr,0,buffer,
               reinterpret_cast<const uint32_t*>(bytes),n,va,3);
}
}
