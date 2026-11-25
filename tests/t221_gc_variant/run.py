#!/usr/bin/env python3
"""Repeat T210 controls, then run a diagnostic Vulkan retirement/reload fixture.
No production GC or proof of19 OOM recovery. See decision.json for composition gate.
"""
import argparse,hashlib,json,os,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);p.add_argument('--upstream',type=Path,required=True);a=p.parse_args()
r=Path(__file__).resolve().parents[2];t=Path(__file__).resolve().parent
a.out.mkdir(parents=True,exist_ok=False)
def run(cmd,**kw):
 result=subprocess.run([str(x) for x in cmd],check=True,text=True,capture_output=True,timeout=120,**kw)
 return result.stdout
run(['python3',t/'t210_run.py','--out',a.out/'t210','--upstream',a.upstream])
flags=['-std=c++20','-O2','-pthread','-D__SWITCH__','-I'+str(r/'renderer/switch_videocore/include')]
command=['g++',*flags,t/'vulkan.cpp',a.out/'t210/writers.o','-Wl,--wrap=memmove','-lvulkan','-o',a.out/'vulkan']
run(command)
env=os.environ.copy();env['VK_ICD_FILENAMES']='/usr/share/vulkan/icd.d/lvp_icd.json'
rows=[]
for repeat in range(5):
 result=json.loads(run([a.out/'vulkan'],env=env));rows.append(result)
 assert result['vkFreeMemory_returned_bytes']>0 and result['partial_reload_mismatched_bytes']==64
 assert result['production_reclaimed_bytes']==0 and not result['production_gc_enabled']
(a.out/'vulkan.json').write_text(json.dumps(rows,indent=2)+'\n')
files=[r/'runtime/switch/source/lift_fast_libc.c',r/'runtime/switch/source/lift_threads.c',r/'renderer/switch_videocore/abi/backend.cpp',r/'renderer/switch_videocore/include/t8_guest_memory.h',r/'renderer/switch_videocore/include/t8_invalidation_queue.h',t/'vulkan.cpp',t/'t210_run.py',a.upstream/'src/common/slot_vector.h']
receipt={'base':'313d3753','control_origin':'f516b470','scope':'native Vulkan fixture, real19 fast-libc prefix, actual upstream SlotVector; modeled retirement, CP mutex and artificial allocation budget; NOT full BufferCache or guest execution','runs':rows,'inputs':{str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in files},'compiler':run(['g++','--version']).splitlines()[0],'build':[str(x) for x in command],'t210':json.loads((a.out/'t210/evidence.json').read_text())}
(a.out/'evidence.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps({'repeats':len(rows),'result':rows[0],'production_composition':'BLOCKED: no all-producer writer/lifetime exclusion'}))
