#!/usr/bin/env python3
"""Compile actual fast-libc writer prefix, inject a two-writer copy pause, check19 contracts.
No production patch, no claim of buffer corruption or a safe eviction implementation.
"""
import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);a=p.parse_args()
r=Path(__file__).resolve().parents[2];a.out.mkdir(parents=True,exist_ok=False)
def run(cmd):return subprocess.run([str(x) for x in cmd],check=True,capture_output=True,text=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
f=r/'runtime/switch/source/lift_fast_libc.c'
baseline=run(['git','-C',r,'show','313d3753:runtime/switch/source/lift_fast_libc.c']).stdout
prefix=baseline.split('/* Tier 2 counts only calls actually served by a native wrapper. */')[0]
assert 'memmove(guest+dst,guest+src,(size_t)n); lift_vc_invalidate_checked(dst,n);' in prefix
source=a.out/'writers.c';source.write_text(prefix)
run(['gcc','-O2','-fno-builtin','-DLIFT_VIDEOCORE','-I'+str(r/'runtime/switch/source'),'-c',source,'-o',a.out/'writers.o'])
flags=['-std=c++20','-O2','-pthread','-D__SWITCH__','-I'+str(r/'renderer/switch_videocore/include')]
run(['g++',*flags,Path(__file__).with_name('writer_window.cpp'),a.out/'writers.o','-Wl,--wrap=memmove','-o',a.out/'control'])
result=run([a.out/'control']);(a.out/'result.json').write_text(result.stdout)
data=json.loads(result.stdout);assert all(data[k] for k in ['two_writers_active_queue_empty','one_completion_drained_other_active','final_content_integrity','mapped_interval_has_no_lifetime_identity','session_only_changes_on_open'])
inputs=[source,r/'runtime/switch/source/lift_videocore_invalidate.h',r/'renderer/switch_videocore/include/t8_invalidation_queue.h',r/'renderer/switch_videocore/include/t8_guest_memory.h']
stub=a.out/'stubs/common';stub.mkdir(parents=True)
(stub/'assert.h').write_text('#pragma once\n#include <cassert>\n#define DEBUG_ASSERT(x) assert(x)\n')
run(['g++','-std=c++20','-O2','-I'+str(a.out/'stubs'),'-I'+str(a.upstream/'src'),Path(__file__).with_name('slot_aba.cpp'),'-o',a.out/'slot_aba'])
slot=run([a.out/'slot_aba']);slot_result=json.loads(slot.stdout)
(a.out/'slot_aba.json').write_text(slot.stdout)
assert slot_result['same_slot_address_size_different_lifetime']
inputs.append(a.upstream/'src/common/slot_vector.h')
receipt=dict(base='313d3753',scope='actual unmodified writer prefix and19 headers; paused memcpy model; not a Vulkan eviction test',results=data,inputs={str(x):sha(x) for x in inputs},slot_aba=slot_result,executable_sha256=sha(a.out/'control'))
(a.out/'evidence.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt,indent=2))
