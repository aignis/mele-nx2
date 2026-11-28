#!/usr/bin/env python3
"""Candidate invariants and reproducible evidence; no physical-cause claim."""
from pathlib import Path
import subprocess,json,hashlib
r=Path(__file__).resolve().parents[2]
s=(r/'renderer/switch_videocore/nro32/src/video_core/texture_cache/texture_cache.cpp').read_text()
a=s.index('T249::EvictionScope recovery');b=s.index('image_id = slot_images.insert',a);s=s[a:b]
for token in ['T718::Collect<ImageId>', 'old.tick_accessed_last >= scheduler.CurrentTick()', 'old.SafeToDownload()', 'ImageFlagBits::GpuModified', 'image_ids.end()', 'FreeImage(old_id)']:
 assert token in s,token
assert 'remaining' not in s
base='a7bf8a98'
for p in ['renderer/switch_videocore/diagnostics/t514_budget.h','renderer/switch_videocore/diagnostics/t249_oom_retry.h']:
 assert (r/p).read_bytes()==subprocess.check_output(['git','-C',str(r),'show',base+':'+p])
image=(r/'renderer/switch_videocore/nro32/src/video_core/texture_cache/image.cpp').read_text()
assert 'ASSERT_MSG(result == VK_SUCCESS' in image
assert 'vkGetImageMemoryRequirements' in image and 'T198::returned.load() - returned_before' in image
bank=json.loads((r/'out/t718/bank.json').read_text());assert bank['status']=='PASS' and len(bank['runs'])==10
print('PASS exact exclusions, unchanged T514/T249 synchronization/assertion, ten Vulkan/VMA scenarios')
