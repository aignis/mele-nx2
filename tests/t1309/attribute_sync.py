#!/usr/bin/env python3
"""Attribute preserved validation messages to linked diagnostic paths, without editing them."""
import argparse,hashlib,json,re,collections
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
lines=(a.run/'qemu.log').read_text(errors='replace').splitlines()
refs=[]
for name,path,lo,hi in [
 ('diagnostic readback','/home/icasula/e1-t590-native-inputs/out/t285/overlay/readback.cpp',10,31),
 ('present output and readback call','/home/icasula/e2-t721-pc-runtime/out/t721/backend.cpp',299,351),
 ('renderer download','/home/icasula/e2-t721-pc-runtime/out/t721/overlay/src/video_core/texture_cache/texture_cache.cpp',79,119)]:
 f=Path(path);b=f.read_bytes();ls=b.decode(errors='replace').splitlines()
 refs.append(dict(role=name,path=path,sha256=hashlib.sha256(b).hexdigest(),first_line=lo,excerpt='\n'.join(f'{i+1}: {ls[i]}' for i in range(lo-1,min(hi,len(ls))))))
hazards={}
for tag in ['SYNC-HAZARD-WRITE-AFTER-READ','SYNC-HAZARD-WRITE-AFTER-WRITE']:
 hits=[dict(line=i+1,message=l) for i,l in enumerate(lines) if tag in l]
 hazards[tag]=dict(count=len(hits),examples=hits[:3])
report=dict(run=str(a.run),log_sha256=hashlib.sha256((a.run/'qemu.log').read_bytes()).hexdigest(),hazards=hazards,
 vuid_counts=dict(collections.Counter(m for l in lines for m in re.findall(r'Validation Error: \[ (VUID-[^ ]+)',l))),
 references=refs,
 attribution=dict(WAR='Presentation diagnostic path: output image is reused with UNDEFINED -> TRANSFER_DST and srcStage NONE in backend.cpp:308; native_readback reads that output in readback.cpp:16. This matches the image transition after COPY_TRANSFER_READ. The named source image in T8_DRAIN_IMAGE is different from this output image.',
 WAW='Readback-associated copy destination reuse: both accesses are CopyImageToBuffer and prior write_barriers is HOST_HOST_READ, matching readback.cpp:17. No buffer handle/allocation range is printed; exact alias and exclusion of internal renderer download cannot be proven by this log alone.',
 scope='All observed sync errors involve the diagnostic copy path or its presentation output. No shader-to-shader hazard observed. This is not evidence of a production DeviceLost cause. No video_core changes made.'),
 specification=[dict(url='https://docs.vulkan.org/spec/latest/chapters/synchronization.html',meaning='WAR requires execution dependency; WAW requires appropriate memory dependency.'),dict(url='https://vulkan.lunarg.com/doc/view/latest/windows/synchronization_usage.html',meaning='Messages identify current/prior accesses and applied synchronization; not root cause of device loss.')],
 movie_end_proven=False)
a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v['count'] for k,v in hazards.items()}))
