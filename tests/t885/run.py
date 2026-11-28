#!/usr/bin/env python3
from pathlib import Path
import subprocess,os,json,re,hashlib,statistics,random
r=Path(__file__).resolve().parents[2];o=r/'out/t885';o.mkdir(parents=True,exist_ok=True)
up=Path('/home/icasula/e3-t5-f952-20261123/upstream');h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
cmd=['c++','-std=c++20','-O2','-pthread','-I'+str(up/'externals/vma/include'),'-I'+str(up/'externals/vulkan-headers/include'),'-I'+str(r/'renderer/switch_videocore/diagnostics'),str(r/'tests/t885/bank.cpp'),'-lvulkan','-o',str(o/'bank')]
with (o/'compile.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
env=dict(os.environ);env['VK_ICD_FILENAMES']=str(next(Path('/usr/share/vulkan/icd.d').glob('lvp*.json')))
rows=[];rng=random.Random(885)
for repeat in range(5):
 for scenario in ['safe64','retained32','fragmented','protected']:
  collectors=['old64','t718'];rng.shuffle(collectors)
  pair=[]
  for collector in collectors:
   command=[str(o/'bank'),scenario,collector];p=subprocess.run(command,env=env,capture_output=True,text=True,timeout=30)
   (o/(f'{repeat}-{scenario}-{collector}.log')).write_text(p.stdout+p.stderr)
   assert p.returncode==0,(command,p.stdout,p.stderr)
   row=dict(re.findall(r'([a-z_]+)=([^ ]+)',p.stdout.strip()));row['repeat']=repeat;row['command']=command;pair.append(row);rows.append(row)
  assert pair[0]['layout']==pair[1]['layout'],pair
summary=[]
for scenario in ['safe64','retained32','fragmented','protected']:
 for collector in ['old64','t718']:
  subset=[x for x in rows if x['scenario']==scenario and x['collector']==collector]
  item=dict(scenario=scenario,collector=collector)
  for key in ['result','returned','freed','after_blocks','after_allocations']:
   vals={int(x[key]) for x in subset};assert len(vals)==1,(key,subset);item[key]=vals.pop()
  for key in ['collector_ns','recovery_ns','total_ns']:
   vals=[int(x[key]) for x in subset];item[key]=dict(min=min(vals),median=statistics.median(vals),max=max(vals))
  summary.append(item)
prior=Path('/home/icasula/e3-t718-memory72/tests/t718/evidence/memory72.json')
# Prove this reuses the T774 fixture and preserves production contracts.
origin=Path('/home/icasula/e3-t718-memory72/tests/t718/exact_bank.cpp')
assert (r/'tests/t885/bank.cpp').read_text().split('// New 80b-derived')[0]==origin.read_text().split('int main(')[0]
for name in ['t249_oom_retry.h','t514_budget.h','t718_image_recovery.h']:
 p=r/'renderer/switch_videocore/diagnostics'/name
 assert p.read_bytes()==subprocess.check_output(['git','-C',str(r),'show','69987ca3:'+str(p.relative_to(r))])
receipt=dict(status='PASS',base='69987ca3',compile=cmd,icd=env['VK_ICD_FILENAMES'],binary_sha256=h(o/'bank'),sources={str(p):h(p) for p in [up/'externals/vma/include/vk_mem_alloc.h',r/'tests/t885/bank.cpp',r/'renderer/switch_videocore/diagnostics/t249_oom_retry.h',r/'renderer/switch_videocore/diagnostics/t514_budget.h',r/'renderer/switch_videocore/diagnostics/t718_image_recovery.h']},reused_T774=dict(commit='480e4317',evidence=str(prior),sha256=h(prior),rerun=False),summary=summary,runs=rows,limits=['Mechanism bank only: real Vulkan/VMA allocations on lavapipe, controlled scheduler completion; no full renderer, guest or FPS claim.','Synthetic known image occupancy in 8 MiB custom pools. Baseline capacity is accounting-only; no reconstruction of actual 80b block layout.','22372352 B is requested through a dedicated VMA buffer, not an invented failed image descriptor. Exact denied/admitted VkDeviceMemory request size asserted.','T514 and T249 unchanged. Old64 uses the preserved retirement quota and same protection classifier/order as T718.','Retained32 proves 127 suballocations freed can return only 16 MiB, insufficient for 21012480 B deficit. Fragmented and protected demonstrate clean unrecoverable OOM.','Timing describes local recovery overhead only; successful recovery requires more work and is not a CPU performance optimization.'])
(o/'evidence.json').write_text(json.dumps(receipt,indent=2)+chr(10))
for row in summary:print(row)
print('PASS forty new paired cases; '+str(o/'evidence.json'))
