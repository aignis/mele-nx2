from pathlib import Path

def apply(upstream: Path, switch):
    rel = 'video_core/buffer_cache/buffer_cache.cpp'
    text = (upstream / 'src' / rel).read_text()
    text = text.replace('#include <algorithm>', '#include <algorithm>\n#include <new>\n#include <stdexcept>\n#include <vk_mem_alloc.h>', 1)
    old = '''        DeleteBuffer(buffer_id);
    };
}
'''
    new = '''        DeleteBuffer(buffer_id);
        return false;
    };
    bool deleted = false;
    lru_cache.ForEachItemBelow(gc_tick - ticks_to_destroy, [&](BufferId buffer_id) {
        if (max_deletions == 0) return true;
        deleted = true;
        return clean_up(buffer_id);
    });
    if (deleted) {
        scheduler.Finish();
        scheduler.PopPendingOperations();
    }
}
'''
    assert old in text
    gc_new = new

    rel = 'video_core/buffer_cache/buffer_cache.cpp'
    text = (upstream / 'src' / rel).read_text()
    text = text.replace('#include <algorithm>', '#include <algorithm>\n#include <new>\n#include <stdexcept>\n#include <vk_mem_alloc.h>', 1)
    gc_old = '''        DeleteBuffer(buffer_id);
    };
}
'''
    assert gc_old in text
    text = text.replace(gc_old, gc_new, 1)
    marker = '''    if (instance.CanReportMemoryUsage()) {
        total_used_memory = instance.GetDeviceMemoryUsage();
    }'''
    replacement = '''    if ((gc_tick & 63) == 0) {
        VmaBudget budgets[VK_MAX_MEMORY_HEAPS]{};
        vmaGetHeapBudgets(instance.GetAllocator(), budgets);
        LOG_INFO(VideoCore, "Buffer GC: requested/live buffer bytes={}, device bytes={}, heap0 usage/budget={}/{}",
                 total_used_memory, instance.GetDeviceMemoryUsage(), budgets[0].usage, budgets[0].budget);
    }
    if (instance.CanReportMemoryUsage()) {
        total_used_memory = instance.GetDeviceMemoryUsage();
    }'''
    assert marker in text
    text = text.replace(marker, replacement, 1)
    text = text.replace('''        if (max_deletions == 0) {
            return;
        }
        --max_deletions;''', '''        if (max_deletions == 0) {
            return true;
        }
        --max_deletions;''', 1)
    old = '''    const BufferId new_buffer_id =
        slot_buffers.insert(instance, scheduler, MemoryUsage::DeviceLocal, overlap.begin,
                            AllFlags | vk::BufferUsageFlagBits::eShaderDeviceAddress, size);'''
    new = '''    BufferId new_buffer_id{};
    try {
        new_buffer_id = slot_buffers.insert(
            instance, scheduler, MemoryUsage::DeviceLocal, overlap.begin,
            AllFlags | vk::BufferUsageFlagBits::eShaderDeviceAddress, size);
    } catch (const std::bad_alloc&) {
        scheduler.Finish();
        const u64 saved_trigger_gc_memory = trigger_gc_memory;
        trigger_gc_memory = 0;
        RunGarbageCollector();
        trigger_gc_memory = saved_trigger_gc_memory;
        try {
            new_buffer_id = slot_buffers.insert(
                instance, scheduler, MemoryUsage::DeviceLocal, overlap.begin,
                AllFlags | vk::BufferUsageFlagBits::eShaderDeviceAddress, size);
        } catch (const std::bad_alloc&) {
            LOG_ERROR(VideoCore, "Vulkan buffer allocation exhausted after GC (requested {} bytes, live buffers {} bytes)", size, total_used_memory);
            throw std::runtime_error("Vulkan buffer allocation failed after garbage collection");
        }
    }'''
    assert old in text
    switch(rel, text.replace(old, new, 1))

    rel = 'video_core/buffer_cache/buffer.cpp'
    text = (upstream / 'src' / rel).read_text()
    text = text.replace('#include <algorithm>', '#include <algorithm>\n#include <new>\n#include <stdexcept>', 1)
    old = '''    ASSERT_MSG(result == VK_SUCCESS, "Failed allocating buffer with error {}",
               vk::to_string(vk::Result{result}));'''
    new = '''    if (result != VK_SUCCESS) {
        if (result == VK_ERROR_OUT_OF_DEVICE_MEMORY || result == VK_ERROR_OUT_OF_HOST_MEMORY) {
            throw std::bad_alloc{};
        }
        throw std::runtime_error("Failed allocating Vulkan buffer: " +
                                 vk::to_string(vk::Result{result}));
    }'''
    assert old in text
    switch(rel, text.replace(old, new, 1))
