from pathlib import Path

def apply(upstream: Path, switch):
    rel = 'video_core/buffer_cache/buffer_cache.cpp'
    text = (upstream / 'src' / rel).read_text()
    text = text.replace('#include <algorithm>',
                        '#include <algorithm>\n#include <cstdlib>\n#include <cstdio>\n#include <cstring>', 1)
    old_callback = '''    const auto write_data = [&]() {
        auto* memory = Core::Memory::Instance();
        for (const auto& copy : copies) {
            const VAddr copy_device_addr = buffer.CpuAddr() + copy.srcOffset;
            const u64 dst_offset = copy.dstOffset - offset;
            memory->TryWriteBacking(std::bit_cast<u8*>(copy_device_addr), download + dst_offset,
                                    copy.size);
        }
        memory_tracker->UnmarkRegionAsGpuModified(device_addr, size);
    };'''
    new_callback = '''    const VAddr buffer_addr = buffer.CpuAddr();
    auto write_data = T8Gc::MakeDeferredReadback(
        std::move(copies), buffer_addr, offset, download, device_addr, size,
        [](VAddr address, const u8* source, u64 copy_size) {
            const bool written = Core::Memory::Instance()->TryWriteBacking(
                std::bit_cast<u8*>(address), source, copy_size);
#ifdef T8_BUFFER_GC_HOST_TEST
            const bool equal = written &&
                               std::memcmp(std::bit_cast<const u8*>(address), source,
                                           copy_size) == 0;
            LOG_INFO(Render, "T8_GC_R1_BYTES_MATCH bytes={} equal={}", copy_size, equal);
            ASSERT_MSG(equal, "GC readback differs from the real GPU staging bytes");
#else
            (void)written;
#endif
        },
        [memory_tracker_ptr = memory_tracker.get()](VAddr address, u64 unmark_size) {
            memory_tracker_ptr->UnmarkRegionAsGpuModified(address, unmark_size);
        },
        [offset](u64 copied_bytes, size_t ranges) {
#ifdef T8_BUFFER_GC_HOST_TEST
            LOG_INFO(Render, "T8_GC_R1_CALLBACK bytes={} ranges={} offset={}", copied_bytes, ranges,
                     offset);
#else
            (void)copied_bytes;
            (void)ranges;
#endif
        });'''
    assert old_callback in text
    text = text.replace(old_callback, new_callback, 1)
    text = text.replace('scheduler.DeferOperation(write_data);',
                        'scheduler.DeferOperation(std::move(write_data));', 1)
    text = text.replace('#include "video_core/buffer_cache/buffer_cache.h"',
                        '#include "video_core/buffer_cache/buffer_cache.h"\n#include "video_core/buffer_cache/t8_gc_readback_callback.h"', 1)
    old = '''        DeleteBuffer(buffer_id);
    };
}
'''
    new = '''        DeleteBuffer(buffer_id);
        // Do not let the next victim reuse a wrapped staging range before this
        // victim's readback callback has copied it back to guest memory.
        scheduler.Finish();
        scheduler.PopPendingOperations();
        return false;
    };
    lru_cache.ForEachItemBelow(gc_tick - ticks_to_destroy, [&](BufferId buffer_id) {
        if (max_deletions == 0) return true;
        return clean_up(buffer_id);
    });
}
'''
    assert old in text
    gc_new = new

    rel = 'video_core/buffer_cache/buffer_cache.cpp'
    gc_old = '''        DeleteBuffer(buffer_id);
    };
}
'''
    assert gc_old in text
    text = text.replace(gc_old, gc_new, 1)
    text = text.replace(
        '''    if (total_used_memory < trigger_gc_memory) {
        return;
    }
    const bool aggressive = total_used_memory >= critical_gc_memory;
    const u64 ticks_to_destroy = std::min<u64>(aggressive ? 80 : 160, gc_tick);
    int max_deletions = aggressive ? 64 : 32;''',
        '''#ifdef T8_BUFFER_GC_HOST_TEST
    const bool force_test_gc = std::getenv("T8_FORCE_BUFFER_GC") != nullptr;
#else
    constexpr bool force_test_gc = false;
#endif
    if (!force_test_gc && total_used_memory < trigger_gc_memory) {
        return;
    }
    const bool aggressive = force_test_gc || total_used_memory >= critical_gc_memory;
    const u64 ticks_to_destroy = force_test_gc ? 0 : std::min<u64>(aggressive ? 80 : 160, gc_tick);
    int max_deletions = force_test_gc ? 64 : (aggressive ? 64 : 32);''', 1)
    text = text.replace('''        if (max_deletions == 0) {
            return;
        }
        --max_deletions;''', '''        if (max_deletions == 0) {
            return true;
        }
        --max_deletions;''', 1)
    # R2/R3 remain intentionally disabled: allocation keeps upstream ASSERT behavior and
    # CreateBuffer performs no emergency GC/retry until ownership/safe-point work lands.
    switch(rel, text)
