"""G1/G2 host and Switch overlays over pristine f952; no upstream edits."""
from pathlib import Path

def once(text, old, new):
    if text.count(old) != 1:
        raise RuntimeError(f"overlay anchor count {text.count(old)}: {old[:70]}")
    return text.replace(old, new, 1)

def apply(upstream: Path, root: Path, save, switch):
    def original(rel):
        return (upstream / 'src' / rel).read_text()
    def generated(rel):
        return (root / 'src' / rel).read_text()

    rel = 'video_core/renderer_vulkan/vk_scheduler.h'
    x = original(rel)
    x = once(x, '    void PopPendingOperations();',
             '    void PopPendingOperations();\n    void DrainAllDownloadOperations();\n'
             '    void SetNegativeGcCallbackHold(bool enabled);')
    x = once(x, '            priority_pending_ops.emplace(std::move(func), CurrentTick());',
             '            priority_pending_ops.emplace(std::move(func), CurrentTick());\n            ++priority_pending_ops_submitted;')
    x = once(x, '    std::condition_variable_any priority_pending_ops_cv;',
             '    std::condition_variable_any priority_pending_ops_cv;\n'
             '    u64 priority_pending_ops_submitted{};\n'
             '    u64 priority_pending_ops_completed{};\n'
             '    bool negative_gc_callback_hold{};')
    switch(rel, x)

    rel = 'video_core/renderer_vulkan/vk_scheduler.cpp'
    x = generated(rel)
    x = '#include <cstdio>\n' + x
    anchor = 'void Scheduler::PriorityPendingOpsThread(std::stop_token stoken) {'
    x = x.replace('void Scheduler::PopPendingOperations() {',
        '''void Scheduler::SetNegativeGcCallbackHold(bool enabled) {
    std::scoped_lock lk(pending_ops_mutex);
    negative_gc_callback_hold = enabled;
}

void Scheduler::PopPendingOperations() {''', 1)
    x = x.replace('    std::unique_lock lk(pending_ops_mutex);\n    master_semaphore.Refresh();',
                  '    std::unique_lock lk(pending_ops_mutex);\n'
                  '    if (negative_gc_callback_hold) return;\n'
                  '    master_semaphore.Refresh();', 1)
    x = x.replace(anchor,
        '''void Scheduler::DrainAllDownloadOperations() {
    Finish();
#ifdef T8_BUFFER_GC_HOST_TEST
    std::fprintf(stderr, "T8_GC_DRAIN_FINISH\\n");
#endif
    PopPendingOperations();
    std::unique_lock lk(priority_pending_ops_mutex);
    const u64 target = priority_pending_ops_submitted;
    priority_pending_ops_cv.wait(lk, [this, target] {
        return priority_pending_ops_completed >= target;
    });
}

''' + anchor)
    x = x.replace('        op.callback();\n    }\n}',
             '        op.callback();\n        {\n            std::scoped_lock lk(priority_pending_ops_mutex);\n'
             '            ++priority_pending_ops_completed;\n        }\n'
             '        priority_pending_ops_cv.notify_all();\n    }\n}')
    save(rel, x)

    rel = 'video_core/buffer_cache/buffer.h'
    x = original(rel)
    x = once(x, '    void Commit();\n\n    /// Maps and commits',
             '    void Commit();\n\n'
             '    [[nodiscard]] bool WouldWrap(u64 size, u64 alignment = 0) const noexcept;\n'
             '    void InvalidateReadback(const u8* data, u64 size);\n\n'
             '    /// Maps and commits')
    switch(rel, x)

    rel = 'video_core/buffer_cache/buffer.cpp'
    x = original(rel)
    x = once(x, '#include <vk_mem_alloc.h>', '#include <vk_mem_alloc.h>\n#include <cstdlib>\n#include <cstdio>')
    x = once(x, 'std::pair<u8*, u64> StreamBuffer::Map(u64 size, u64 alignment, bool allow_wait) {',
        '''bool StreamBuffer::WouldWrap(u64 size, u64 alignment) const noexcept {
    const u64 aligned = alignment ? Common::AlignUp(offset, alignment) : offset;
    return size > size_bytes - std::min<u64>(aligned, size_bytes);
}

void StreamBuffer::InvalidateReadback(const u8* data, u64 size) {
#ifdef T8_BUFFER_GC_HOST_TEST
    const bool force_noncoherent = std::getenv("T8_GC_NONCOHERENT") != nullptr;
#else
    constexpr bool force_noncoherent = false;
#endif
    if (is_coherent && !force_noncoherent) return;
    ASSERT(usage == MemoryUsage::Download);
    ASSERT(data >= mapped_data.data() && size <= mapped_data.size() - (data - mapped_data.data()));
    vmaInvalidateAllocation(instance->GetAllocator(), buffer.allocation,
                            data - mapped_data.data(), size);
#ifdef T8_BUFFER_GC_HOST_TEST
    std::fprintf(stderr, "T8_GC_INVALIDATE_AFTER_GPU size=%llu\\n", (unsigned long long)size);
#endif
}

std::pair<u8*, u64> StreamBuffer::Map(u64 size, u64 alignment, bool allow_wait) {''')
    x = once(x, '    mapped_size = size;\n\n    if (alignment > 0)',
             '    if (usage == MemoryUsage::Download && WouldWrap(size, alignment)) {\n'
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '        std::fprintf(stderr, \"T8_GC_WRAP offset=%llu size=%llu\\n\",\n'
             '                     (unsigned long long)offset, (unsigned long long)size);\n'
             '        if (!std::getenv(\"T8_GC_NEGATIVE\"))\n'
             '#endif\n'
             '            scheduler->DrainAllDownloadOperations();\n    }\n\n'
             '    mapped_size = size;\n\n    if (alignment > 0)')
    switch(rel, x)

    rel = 'video_core/buffer_cache/memory_tracker.h'
    x = original(rel)
    x = once(x, '    /// Unmark region as modified from the host GPU',
        '''    /// Keep the CPU dirty decision and guest write under one tracker lock.
    template <typename Writer>
    bool WriteGpuReadbackIfCpuClean(VAddr addr, u64 size, Writer&& writer) {
        bool success = true;
        IteratePages<false>(addr, size, [&](RegionManager* manager, u64 offset, size_t amount) {
            std::scoped_lock lk{manager->lock};
            if (!manager->template IsRegionModified<Type::CPU>(offset, amount)) {
                success &= writer(manager->GetCpuAddr() + offset, amount);
            }
        });
        return success;
    }

    /// Unmark region as modified from the host GPU''')
    switch(rel, x)

    rel = 'video_core/buffer_cache/buffer_cache.cpp'
    x = '#include <thread>\n#include <chrono>\n' + generated(rel)
    x = x.replace('    // Set up garbage collection parameters',
             '    LOG_INFO(Render, "T8_GC_DOWNLOAD_COHERENT {}", download_buffer.is_coherent);\n\n'
             '    // Set up garbage collection parameters')
    x = once(x, '        [](VAddr address, const u8* source, u64 copy_size) {',
             '        [this](VAddr address, const u8* source, u64 copy_size) {')
    x = once(x, '            const bool written = Core::Memory::Instance()->TryWriteBacking(\n'
                 '                std::bit_cast<u8*>(address), source, copy_size);',
        '''            download_buffer.InvalidateReadback(source, copy_size);
            bool written = true;
            constexpr u64 page_size = 4096;
            for (u64 done = 0; done < copy_size;) {
                const VAddr page_addr = address + done;
                const u64 chunk = std::min<u64>(copy_size - done,
                                                page_size - (page_addr & (page_size - 1)));
                written &= memory_tracker->WriteGpuReadbackIfCpuClean(
                    page_addr, chunk, [&](VAddr target, u64 amount) {
                        const u64 source_offset = target - address;
                        const bool copied = Core::Memory::Instance()->TryWriteBacking(
                            std::bit_cast<u8*>(target), source + source_offset, amount);
                        return copied && std::memcmp(std::bit_cast<const u8*>(target),
                                                     source + source_offset, amount) == 0;
                    });
                done += chunk;
            }''')
    # This diagnostic equality is meaningful only for pages actually written.
    x = once(x, '            bool written = true;',
             '            bool written = true;\n#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '            if (std::getenv(\"T8_GC_PATTERN_TEST\")) {\n'
             '                for (u64 i = 0; i < copy_size; ++i)\n'
             '                    ASSERT_MSG(source[i] == static_cast<u8>(0x31 + ((address + i) >> 16) % 127), \"GC pattern mismatch at {}\", i);\n'
             '            }\n#endif')
    x = once(x, '            const bool equal = written &&\n                               std::memcmp(std::bit_cast<const u8*>(address), source,\n                                           copy_size) == 0;',
             '            const bool equal = written;')
    x = once(x, '            memory_tracker_ptr->UnmarkRegionAsGpuModified(address, unmark_size);',
             '            memory_tracker_ptr->UnmarkRegionAsGpuModified(address, unmark_size);\n'
             '            memory_tracker_ptr->MarkRegionAsCpuModified(address, unmark_size);\n'
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '            ASSERT_MSG(!memory_tracker_ptr->IsRegionGpuModified(address, unmark_size),\n'
             '                       \"GC tracker remained GPU-modified\");\n'
             '#endif')
    x = once(x, '    int max_deletions = force_test_gc ? 64 : (aggressive ? 64 : 32);',
             '    int max_deletions = force_test_gc ? 64 : (aggressive ? 64 : 32);\n'
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '    if (force_test_gc) std::fprintf(stderr, \"T8_GC_BATCH_BEGIN tick=%llu\\n\",\n'
             '                                      (unsigned long long)gc_tick);\n'
             '#endif')
    x = once(x, '    int max_deletions = force_test_gc ? 64 : (aggressive ? 64 : 32);',
             '    int max_deletions = force_test_gc ? 64 : (aggressive ? 64 : 32);\n'
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '    if (force_test_gc && gc_tick == 0 && std::getenv("T8_GC_PREWARM")) {\n'
             '        const auto [dummy, dummy_offset] = download_buffer.Map(20_MB);\n'
             '        ASSERT(dummy != nullptr);\n'
             '        (void)dummy_offset;\n'
             '        download_buffer.Commit();\n'
             '        std::fprintf(stderr, "T8_GC_PREWARM bytes=20971520\\n");\n'
             '    }\n'
             '#endif')
    x = x.replace('    const auto clean_up = [&](BufferId buffer_id) {',
        '''#ifdef T8_BUFFER_GC_HOST_TEST
    if (force_test_gc && gc_tick == 1 && std::getenv("T8_GC_PRIORITY_TEST")) {
        auto [probe, probe_offset] = download_buffer.Map(32768);
        download_buffer.Commit();
        scheduler.EndRendering();
        scheduler.CommandBuffer().fillBuffer(download_buffer.Handle(), probe_offset, 32768, 0xd7d7d7d7);
        scheduler.DeferPriorityOperation([this, probe] {
            std::this_thread::sleep_for(std::chrono::milliseconds(100));
            download_buffer.InvalidateReadback(probe, 32768);
            for (u64 i=0; i<32768; ++i) ASSERT_MSG(probe[i] == 0xd7, "priority ring corruption");
            std::fprintf(stderr, "T8_GC_PRIORITY_BYTES_PASS\\n");
        });
        std::fprintf(stderr, "T8_GC_PRIORITY_QUEUED\\n");
    }
#endif
    const auto clean_up = [&](BufferId buffer_id) {''', 1)
    x = x.replace('    const auto clean_up = [&](BufferId buffer_id) {',
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '    if (std::getenv("T8_GC_NEGATIVE")) scheduler.SetNegativeGcCallbackHold(true);\n'
             '#endif\n'
             '    const auto clean_up = [&](BufferId buffer_id) {')
    x = x.replace('        --max_deletions;\n        Buffer& buffer = slot_buffers[buffer_id];',
             '        --max_deletions;\n        Buffer& buffer = slot_buffers[buffer_id];\n'
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '        if (std::getenv(\"T8_GC_PATTERN_TEST\")) {\n'
             '            for (u64 pos = 0; pos < buffer.SizeBytes(); pos += 4096) {\n'
             '                const u32 byte = 0x31 + ((buffer.CpuAddr() + pos) >> 16) % 127;\n'
             '                buffer.Fill(pos, static_cast<u32>(std::min<u64>(4096, buffer.SizeBytes()-pos) & ~3ULL), byte * 0x01010101);\n'
             '            }\n'
             '        }\n'
             '#endif')
    x = x.replace('        memory_tracker->MarkRegionAsCpuModified(buffer.CpuAddr(), buffer.SizeBytes());\n'
                '        DeleteBuffer(buffer_id);', '        DeleteBuffer(buffer_id);')
    x = once(x, '        scheduler.Finish();\n        scheduler.PopPendingOperations();\n        return false;',
             '        return false;')
    x = once(x, '    lru_cache.ForEachItemBelow(gc_tick - ticks_to_destroy, [&](BufferId buffer_id) {\n'
                '        if (max_deletions == 0) return true;\n        return clean_up(buffer_id);\n    });',
             '    lru_cache.ForEachItemBelow(gc_tick - ticks_to_destroy, [&](BufferId buffer_id) {\n'
             '        if (max_deletions == 0) return true;\n        return clean_up(buffer_id);\n    });\n'
             '    if (max_deletions != (force_test_gc ? 64 : (aggressive ? 64 : 32))) {\n'
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '        if (std::getenv(\"T8_GC_NEGATIVE\")) {\n'
             '            scheduler.Finish();\n            scheduler.PopPendingOperations();\n'
             '        } else\n'
             '#endif\n'
             '            scheduler.DrainAllDownloadOperations();\n    }')
    x = once(x, '    if (max_deletions != (force_test_gc ? 64 : (aggressive ? 64 : 32))) {',
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '    if (std::getenv("T8_GC_NEGATIVE")) scheduler.SetNegativeGcCallbackHold(false);\n'
             '#endif\n'
             '    if (max_deletions != (force_test_gc ? 64 : (aggressive ? 64 : 32))) {')
    x = once(x, '    if (max_deletions != (force_test_gc ? 64 : (aggressive ? 64 : 32))) {',
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '    if (force_test_gc) std::fprintf(stderr, "T8_GC_BATCH_END tick=%llu remaining=%d\\n",\n'
             '                                      (unsigned long long)gc_tick, max_deletions);\n'
             '#endif\n'
             '    if (max_deletions != (force_test_gc ? 64 : (aggressive ? 64 : 32))) {')
    save(rel, x)

    rel = 'video_core/texture_cache/texture_cache.cpp'
    x = original(rel)
    x = once(x, '#include <xxhash.h>', '#include <xxhash.h>\n#include <cstdlib>\n#include <thread>\n#include <chrono>')
    x = once(x, '        Core::Memory::Instance()->TryWriteBacking(std::bit_cast<u8*>(image.info.guest_address),\n'
                '                                                  download, download_size);',
             '        download_buffer.InvalidateReadback(download, download_size);\n'
             '        Core::Memory::Instance()->TryWriteBacking(std::bit_cast<u8*>(image.info.guest_address),\n'
             '                                                  download, download_size);')
    x = once(x, '[this, device_addr = image.info.guest_address, download, download_size] {\n'
                '                Core::Memory::Instance()->TryWriteBacking',
             '[this, &download_buffer, device_addr = image.info.guest_address, download, download_size] {\n'
             '                download_buffer.InvalidateReadback(download, download_size);\n'
             '                Core::Memory::Instance()->TryWriteBacking')
    x = once(x, '        pressured = total_used_memory >= pressure_gc_memory;',
             '        pressured = total_used_memory >= pressure_gc_memory;\n'
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '        if (std::getenv(\"T8_GC_FORCE_TEXTURE_ASYNC\")) pressured = true;\n'
             '#endif')
    x = x.replace('        ticks_to_destroy = std::min(ticks_to_destroy, gc_tick);',
             '        ticks_to_destroy = std::min(ticks_to_destroy, gc_tick);\n'
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '        if (std::getenv(\"T8_GC_FORCE_TEXTURE_ASYNC\")) ticks_to_destroy = 0;\n'
             '#endif')
    x = once(x, '        scheduler.DeferPriorityOperation(\n',
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '        LOG_INFO(Render, \"T8_GC_TEXTURE_ASYNC_QUEUED size={} offset={}\", download_size, offset);\n'
             '#endif\n'
             '        scheduler.DeferPriorityOperation(\n')
    x = once(x, '                download_buffer.InvalidateReadback(download, download_size);\n',
             '                download_buffer.InvalidateReadback(download, download_size);\n'
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '                LOG_INFO(Render, \"T8_GC_TEXTURE_ASYNC_DONE size={}\", download_size);\n'
             '#endif\n')
    x = once(x, '        const bool download = image.SafeToDownload();',
             '        bool download = image.SafeToDownload();\n'
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '        static bool forced_async_once = false;\n'
             '        if (!forced_async_once && std::getenv("T8_GC_FORCE_TEXTURE_ASYNC") &&\n'
             '            !image.info.IsTiled() && image.info.guest_size > 0) {\n'
             '            image.flags |= ImageFlagBits::GpuModified;\n'
             '            download = true;\n'
             '            forced_async_once = true;\n'
             '        }\n'
             '#endif')
    x = once(x, '                LOG_INFO(Render, "T8_GC_TEXTURE_ASYNC_DONE size={}", download_size);',
             '#ifdef T8_BUFFER_GC_HOST_TEST\n'
             '                if (std::getenv("T8_GC_FORCE_TEXTURE_ASYNC"))\n'
             '                    std::this_thread::sleep_for(std::chrono::milliseconds(100));\n'
             '#endif\n'
             '                LOG_INFO(Render, "T8_GC_TEXTURE_ASYNC_DONE size={}", download_size);')
    switch(rel, x)
