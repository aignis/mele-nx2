#!/usr/bin/env python3
# Produce isolated sources from the accepted f952 overlay.
import argparse
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--upstream',type=Path,required=True);p.add_argument('--instance-overlay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
b=(a.upstream/'src/video_core/buffer_cache/buffer.cpp').read_text()
needle='    ASSERT_MSG(result == VK_SUCCESS, "Failed allocating buffer with error {}",'
assert b.count(needle)==1
b=b.replace('#include <vk_mem_alloc.h>','#include <vk_mem_alloc.h>\n#ifdef __SWITCH__\n#include "t8_oom_diag.cpp"\n#endif',1).replace(needle,'#ifdef __SWITCH__\n    if (result != VK_SUCCESS) t8_oom_report(allocator, &buffer_ci_unsafe, &alloc_ci, result);\n#endif\n'+needle,1)
i=a.instance_overlay.read_text();assert i.startswith('#ifdef __SWITCH__\n');i=i.replace('#include <vk_mem_alloc.h>','#include <vk_mem_alloc.h>\n#include "t8_oom_diag.h"',1)
needle='    const VkResult result = vmaCreateAllocator(&allocator_info, &allocator);\n    if (result != VK_SUCCESS) {'
replacement='    const VkResult result = vmaCreateAllocator(&allocator_info, &allocator);\n    if (result == VK_SUCCESS) {\n        auto query = reinterpret_cast<PFN_vkGetDeviceBufferMemoryRequirements>(\n            VULKAN_HPP_DEFAULT_DISPATCHER.vkGetDeviceProcAddr(*device, "vkGetDeviceBufferMemoryRequirements"));\n        t8_oom_init(allocator, *device, supports_memory_budget, allocator_info.flags, query);\n    }\n    if (result != VK_SUCCESS) {'
assert i.count(needle)==2;i=i.replace(needle,replacement,1)
for path,data in [('src/video_core/buffer_cache/buffer.cpp',b),('src/video_core/renderer_vulkan/vk_instance.cpp',i)]:
 target=a.output/path;target.parent.mkdir(parents=True,exist_ok=True);target.write_text(data)
