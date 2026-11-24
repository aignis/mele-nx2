"""Terminal UniqueBuffer hook, composed after G3 (or G4), independent of GC policy.
Owns buffer.cpp failure sites and allocator diagnostic initialization only.
053c7d1f diagnostics are carried byte-for-byte; no GC recovery/retry is introduced.
"""
from pathlib import Path
from t8_gc_g4_overlay import _unwrap, _rewrap, _once

def apply(upstream: Path, root: Path, save, switch):
    rel = "video_core/buffer_cache/buffer.cpp"
    path = root / "src" / rel
    pre, cond, branch, original = _unwrap(path.read_text())
    branch = _once(branch, '#include <vk_mem_alloc.h>',
                   '#include <vk_mem_alloc.h>\n#include "t8_buffer_fatal_diag.cpp"')
    old = """        // G4 hook point (t8_oom_report from 053c7d1f): buffer_ci_unsafe, alloc_ci and
        // result remain in scope here for the terminal OOM composition. Ownership is
        // never published on failure, so this UniqueBuffer stays empty (null handles,
        // bda_addr 0).
        return result;"""
    new = """        t8_buffer_fatal(allocator, &buffer_ci_unsafe, &alloc_ci,
                        T8_BUFFER_VMA_FAILURE, result);"""
    branch = _once(branch, old, new)
    branch = _once(branch, """            vmaDestroyBuffer(allocator, unsafe_buffer, new_allocation);
            return VK_ERROR_UNKNOWN;""", """            vmaDestroyBuffer(allocator, unsafe_buffer, new_allocation);
            t8_buffer_fatal(allocator, &buffer_ci_unsafe, &alloc_ci,
                            T8_BUFFER_BDA_ZERO, VK_SUCCESS);""")
    branch = _once(branch, ': device{device_}, allocator{allocator_} {}',
                   ': device{device_}, allocator{allocator_}, allocation{VK_NULL_HANDLE} {}')
    save(rel, _rewrap(pre, cond, branch, original))
    # Both generated Switch and host branches receive a compile-time-gated init.
    # No allocator-layout or GC policy change is involved.
    rel = "video_core/renderer_vulkan/vk_instance.cpp"
    text = (root / "src" / rel).read_text()
    include = '#include <vk_mem_alloc.h>'
    if text.count(include) != 2: raise RuntimeError('Unexpected VMA include count')
    text = text.replace(include, include + '\n#if defined(__SWITCH__) || defined(T8_BUFFER_GC_HOST_TEST)\n#include "t8_buffer_fatal_diag.h"\n#endif')
    old = '    const VkResult result = vmaCreateAllocator(&allocator_info, &allocator);'
    count = text.count(old)
    if count != 2: raise RuntimeError(f'Unexpected allocator-init branch count: {count}')
    text = text.replace(old, old + """
#if defined(__SWITCH__) || defined(T8_BUFFER_GC_HOST_TEST)
    if (result == VK_SUCCESS) {
        auto query = reinterpret_cast<PFN_vkGetDeviceBufferMemoryRequirements>(
            VULKAN_HPP_DEFAULT_DISPATCHER.vkGetDeviceProcAddr(*device, "vkGetDeviceBufferMemoryRequirements"));
        t8_buffer_diag_init(allocator, *device, supports_memory_budget, allocator_info.flags, query);
    }
#endif""")
    save(rel, text)
    # Embed the diagnostics in buffer.cpp, with header-only declarations for instance.
    diag = Path(__file__).resolve().parents[1] / 'renderer/switch_videocore/diagnostics'
    for name in ['t8_oom_diag.h','t8_oom_diag.cpp','t8_buffer_fatal_diag.h','t8_buffer_fatal_diag.cpp']:
        target = root / 'include' / name
        target.write_bytes((diag / name).read_bytes())
