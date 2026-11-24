// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once

#include <cstddef>
#include <utility>

#include "common/types.h"

namespace T8Gc {

template <typename Copies, typename Writer, typename Unmark, typename Observe>
auto MakeDeferredReadback(Copies copies, VAddr buffer_addr, u64 staging_offset,
                          const u8* download, VAddr device_addr, u64 size, Writer writer,
                          Unmark unmark, Observe observe) {
    return [copies = std::move(copies), buffer_addr, staging_offset, download, device_addr, size,
            writer = std::move(writer), unmark = std::move(unmark),
            observe = std::move(observe)]() mutable {
        u64 copied_bytes = 0;
        for (const auto& copy : copies) {
            const VAddr copy_device_addr = buffer_addr + copy.srcOffset;
            const u64 download_offset = copy.dstOffset - staging_offset;
            writer(copy_device_addr, download + download_offset, copy.size);
            copied_bytes += copy.size;
        }
        unmark(device_addr, size);
        observe(copied_bytes, copies.size());
    };
}

} // namespace T8Gc
