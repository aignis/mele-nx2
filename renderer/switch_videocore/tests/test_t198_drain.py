#!/usr/bin/env python3
"""No seeds/guest. Real Vulkan/VMA budget and GPU copy, exact emitted normal
queue pop and DeleteBuffer bodies, production preallocation helper and counters.
"""
import argparse,json,os,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--overlay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[3];d=r/'renderer/switch_videocore/diagnostics';u=Path('/home/icasula/e3-t5-f952-20261123/upstream')
cache=(a.overlay/'src/video_core/buffer_cache/buffer_cache.cpp').read_text();scheduler=(a.overlay/'src/video_core/renderer_vulkan/vk_scheduler.cpp').read_text()
assert cache.index('T198::BeforeReserve(scheduler);')<cache.index('const auto original_addr = device_addr;')
assert 'T198::BeforeReserve' not in cache[cache.index('const auto original_addr = device_addr;'):]
pop=re.search(r'void Scheduler::PopPendingOperations\(\) \{.*?\n}',scheduler,re.S)[0]
delete=re.search(r'void BufferCache::DeleteBuffer\(BufferId buffer_id\) \{.*?\n}',cache,re.S)[0]
source=(r/'renderer/switch_videocore/tests/t198_drain_fixture.cpp').read_text().replace('// POP_BODY',pop).replace('// DELETE_BODY',delete);(a.output/'driver.cpp').write_text(source)
flags=['-std=c++20','-O2','-pthread','-I'+str(d),'-I'+str(r/'runtime/switch/source'),'-I'+str(u/'externals/vma/include'),'-I'+str(u/'externals/vulkan-headers/include')]
subprocess.run(['cc','-std=c11','-O2','-c',str(r/'runtime/switch/source/lift_session.c'),'-o',str(a.output/'session.o')],check=True)
for enabled in [0,1]:
 cmd=['c++',*flags,'-DT198_PREALLOC_DRAIN='+str(enabled),str(a.output/'driver.cpp'),str(d/'t196_buffer_diag.cpp'),str(a.output/'session.o'),'-lvulkan','-o',str(a.output/f'driver-{enabled}')]
 with (a.output/f'compile-{enabled}.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
env=dict(os.environ);icds=list(Path('/usr/share/vulkan/icd.d').glob('lvp*.json'));assert icds;env['VK_ICD_FILENAMES']=str(icds[0])
results=[]
for budget,completed,enabled in [(5,1,0),(5,1,1),(4,1,0),(4,1,1),(4,0,1),(4,2,1)]:
 directory=a.output/f'budget{budget}-complete{completed}-drain{enabled}';directory.mkdir()
 cmd=[str(a.output/f'driver-{enabled}'),str(directory),str(budget),str(completed)]
 proc=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env);(directory/'run.log').write_text(proc.stdout);assert proc.returncode==0,proc.stdout
 line=next(l for l in proc.stdout.splitlines() if l.startswith('RESULT '));row={k:int(v) for k,v in re.findall(r'(\w+)=(-?\d+)',line)};assert row['contents']==1 and row['errors']==0
 trace=next(directory.rglob('t8-buffer.log')).read_text();assert 'event=prealloc_drain' in trace
 if enabled and completed==1:assert row['returned']==1048576 and 'callback_skip=1' in trace
 else:assert row['returned']==0
 results.append(row)
a0,a1,b0,b1,c,already_drained=results
assert a0['reserve']==a1['reserve']==b1['reserve']==0
assert a0['peak']==4194304 and a1['peak']==3145728
assert b0['reserve']==c['reserve']==-2
assert already_drained['returned']==0 and already_drained['reserve']==0
(a.output/'results.json').write_text(json.dumps({'scope':'native Vulkan fixture; exact queue/DeleteBuffer bodies; no guest replay or active eviction','cases':results},indent=2))
print(json.dumps(results,indent=2));print('PASS normal queued destruction, GPU fusion completion, reentrancy skip, real vkFreeMemory credits, budget/copy/reuse',flush=True)
