#!/usr/bin/env python3
"""Apply to T196 output plus exact18 scheduler. No active-resource eviction.
Three sources are emitted; buffer.cpp is copied from T196 to rebuild its included
updated diagnostics. Instance and cache are patched; scheduler is a fourth TU.
"""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
for name in ['source','scheduler-source','output']:p.add_argument('--'+name,type=Path,required=True)
a=p.parse_args()
def once(s,old,new):
 assert s.count(old)==1,(old,s.count(old));return s.replace(old,new,1)
result={}
for rel in ['buffer_cache/buffer_cache.cpp','buffer_cache/buffer.cpp','renderer_vulkan/vk_instance.cpp','renderer_vulkan/vk_scheduler.cpp']:
 s=((a.scheduler_source if rel.endswith('vk_scheduler.cpp') else a.source)/'src/video_core'/rel).read_text(); assert 'T198::' not in s
 if rel.endswith('buffer_cache.cpp'):
  s=once(s,'#include "t196_buffer_diag.h"','#include "t196_buffer_diag.h"\n#include "t198_prealloc_drain.h"')
  s=once(s,'    const auto original_addr = device_addr;', '    T198::BeforeReserve(scheduler);\n    const auto original_addr = device_addr;')
 elif rel.endswith('vk_instance.cpp'):
  s=once(s,'#include "t196_buffer_diag.h"','#include "t196_buffer_diag.h"\n#include "t198_prealloc_drain.h"')
  s=once(s,'        .vkAllocateMemory = t196_wrap_allocate(VULKAN_HPP_DEFAULT_DISPATCHER.vkAllocateMemory),', '        .vkAllocateMemory = t196_wrap_allocate(VULKAN_HPP_DEFAULT_DISPATCHER.vkAllocateMemory),\n        .vkFreeMemory = T198::WrapFree(VULKAN_HPP_DEFAULT_DISPATCHER.vkFreeMemory),')
  needle='        .pVulkanFunctions = &functions,';assert s.count(needle)==2
  s=s.replace(needle,'        .pDeviceMemoryCallbacks = &T198::memory_callbacks,\n'+needle,1)
 elif rel.endswith('vk_scheduler.cpp'):
  needle='#include "video_core/renderer_vulkan/vk_scheduler.h"';assert s.count(needle)==2
  s=s.replace(needle,needle+'\n#include "t198_prealloc_drain.h"',1)
  needle='    std::unique_lock lk(pending_ops_mutex);\n    master_semaphore.Refresh();';assert s.count(needle)==2
  s=s.replace(needle,'    std::unique_lock lk(pending_ops_mutex);\n    T198::CallbackScope callback_scope;\n    master_semaphore.Refresh();',1)
 result[rel]=s
a.output.mkdir(parents=True,exist_ok=False)
for rel,s in result.items():
 dst=a.output/'src/video_core'/rel;dst.parent.mkdir(parents=True,exist_ok=True);dst.write_text(s)
print(json.dumps({rel:hashlib.sha256(s.encode()).hexdigest() for rel,s in result.items()},indent=2))
