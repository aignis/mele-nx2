#!/usr/bin/env python3
# Directed native Vulkan/VMA sequence, actual emitted ResolveOverlaps + policy.
# No guest, no seeds, no preallocation drain; both variants submit/free identically.
import argparse,json,os,re,subprocess,statistics
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--overlay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[3];u=Path('/home/icasula/e3-t5-f952-20261123/upstream');d=r/'renderer/switch_videocore/diagnostics'
s=(a.overlay/'src/video_core/buffer_cache/buffer_cache.cpp').read_text();assert 'T198::' not in s
resolve=re.search(r'BufferCache::OverlapResult BufferCache::ResolveOverlaps.*?\n}',s,re.S)[0]
source=(r/'renderer/switch_videocore/tests/t209_growth_fixture.cpp').read_text().replace('// RESOLVE_BODY',resolve);(a.output/'driver.cpp').write_text(source)
for adaptive in [0,1]:
 cmd=['c++','-std=c++20','-O2','-pthread','-I'+str(d),'-I'+str(u/'externals/vma/include'),'-I'+str(u/'externals/vulkan-headers/include'),'-DT209_ADAPTIVE_GROWTH='+str(adaptive),str(a.output/'driver.cpp'),'-lvulkan','-o',str(a.output/f'driver-{adaptive}')]
 with (a.output/f'compile-{adaptive}.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
env=dict(os.environ);icds=list(Path('/usr/share/vulkan/icd.d').glob('lvp*.json'));assert icds;env['VK_ICD_FILENAMES']=str(icds[0])
M=1048576
cases={'burst':(1,8,32768,64*M,1,0),'stream':(160,8,32768,256*M,1,0),'return':(160,8,32768,256*M,1,1),'low_pressure':(160,8,512*M,256*M,1,1),'constrained_stream':(160,8,32768,64*M,1,0),'budget':(1,8,32768,M,1,0)}
results={}
for name,args in cases.items():
 results[name]={}
 for adaptive in [0,1]:
  observations=[]
  for repeat in range(3):
   proc=subprocess.run([str(a.output/f'driver-{adaptive}'),*map(str,args)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env);(a.output/f'{name}-{adaptive}-{repeat}.log').write_text(proc.stdout);assert proc.returncode==0,proc.stdout
   line=next(l for l in proc.stdout.splitlines() if l.startswith('RESULT '));row={k:int(v) for k,v in re.findall(r'(\w+)=(-?\d+)',line)};assert row['contents']==1;observations.append(row)
  stable=[{k:v for k,v in row.items() if k!='elapsed_us'} for row in observations];assert stable[0]==stable[1]==stable[2]
  results[name][str(adaptive)]={**stable[0],'bank_median_us':statistics.median(row['elapsed_us'] for row in observations)}
assert results['burst']['1']['peak']<results['burst']['0']['peak']
for case in ['stream','return']:
 assert results[case]['0']['failed_step']==results[case]['1']['failed_step']==-1
 assert results[case]['1']['peak']<results[case]['0']['peak']
 assert results[case]['1']['copied']<results[case]['0']['copied']
assert results['return']['1']['reserves']>results['return']['0']['reserves']
assert results['budget']['0']['failed_step']==0 and results['budget']['1']['failed_step']==-1
for key in ['peak','reserves','fusions','copied','anticipation','failed_step']:
 assert results['low_pressure']['0'][key]==results['low_pressure']['1'][key]
(a.output/'results.json').write_text(json.dumps({'scope':'real native Vulkan/VMA; emitted ResolveOverlaps, no guest or NVK performance claim; median includes bank validation','cases':results},indent=2))
print(json.dumps(results,indent=2));print('PASS range/content/budget/low-pressure invariance; repeated-fusion tradeoff measured')
