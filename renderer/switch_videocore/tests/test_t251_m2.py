#!/usr/bin/env python3
import argparse,json,os,re,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--overlay',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
r=Path(__file__).resolve().parents[3];u=Path('/home/icasula/e3-t5-f952-20261123/upstream');d=r/'renderer/switch_videocore/diagnostics'
s=(a.overlay/'src/video_core/buffer_cache/buffer_cache.cpp').read_text()
resolve=re.search(r'BufferCache::OverlapResult BufferCache::ResolveOverlaps.*?\n}',s,re.S)[0]
source=(r/'renderer/switch_videocore/tests/t251_m2_fixture.cpp').read_text().replace('// RESOLVE_BODY',resolve);(a.output/'driver.cpp').write_text(source)
for mode in [0,1,2]:
 cmd=['c++','-std=c++20','-O2','-pthread','-I'+str(d),'-I'+str(u/'externals/vma/include'),'-I'+str(u/'externals/vulkan-headers/include'),'-DT209_ADAPTIVE_GROWTH='+str(int(mode==2)),'-DM2_ENABLED='+str(int(mode==1)),str(a.output/'driver.cpp'),'-lvulkan','-o',str(a.output/f'driver-{mode}')]
 with (a.output/f'compile-{mode}.log').open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
cmd=['c++','-std=c++20','-O2','-I'+str(d),'-I'+str(u/'externals/vma/include'),'-I'+str(u/'externals/vulkan-headers/include'),str(r/'renderer/switch_videocore/tests/t251_retry_fixture.cpp'),'-o',str(a.output/'retry')]
subprocess.run(cmd,check=True);subprocess.run([str(a.output/'retry')],check=True)
env=dict(os.environ);env['VK_ICD_FILENAMES']=str(next(Path('/usr/share/vulkan/icd.d').glob('lvp*.json')))
proc=subprocess.run([str(a.output/'driver-1'),'requirements'],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env);(a.output/'requirements.log').write_text(proc.stdout);assert proc.returncode==0,proc.stdout
M=1048576
cases={'burst':(1,8,32768,64*M,1,0),'stream':(160,8,32768,256*M,1,0),'return':(160,8,32768,256*M,1,1),'constrained':(160,8,32768,64*M,1,0),'budget':(1,8,32768,M,1,0)}
results={}
for name,args in cases.items():
 results[name]={}
 for mode in [0,1,2]:
  observations=[]
  for repeat in range(3):
   proc=subprocess.run([str(a.output/f'driver-{mode}'),*map(str,args)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,env=env);(a.output/f'{name}-{mode}-{repeat}.log').write_text(proc.stdout);assert proc.returncode==0,proc.stdout
   row={k:int(v) for k,v in re.findall(r'(\w+)=(-?\d+)',next(l for l in proc.stdout.splitlines() if l.startswith('RESULT ')))};assert row['contents']==1
   row['driver_calls']=int(re.search(r'DRIVER calls=(\d+)',proc.stdout)[1]);row['memory_types']=[dict((k,int(v)) for k,v in re.findall(r'(\w+)=(\d+)',line)) for line in proc.stdout.splitlines() if line.startswith('TYPE ')];row.pop('elapsed_us');observations.append(row)
  assert observations[0]==observations[1]==observations[2];results[name][str(mode)]=observations[0]
for name in ['burst','stream','return']:
 before,after=results[name]['0'],results[name]['1']
 for key in ['fusions','copied','anticipation','failed_step']:assert before[key]==after[key]
 assert after['driver_calls']<before['driver_calls']
(a.output/'results.json').write_text(json.dumps({'scope':'native Vulkan lavapipe, T209 overlap with growth disabled (19 policy); GPU copy/fill/revisit; no NVK claim','cases':results},indent=2));print(json.dumps(results,indent=2))
