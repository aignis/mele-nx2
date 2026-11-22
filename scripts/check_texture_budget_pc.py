"""Compare the existing guest texture cache under bounded retention budgets.
Measured alternations exclude readbacks; verification is separate and compares real images.
"""
import argparse,hashlib,json,os,re,statistics,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--data-root',type=Path,required=True);p.add_argument('--binary',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--budgets',type=int,nargs='+',default=[0,16,64]);p.add_argument('--reuse',action='store_true');a=p.parse_args()
root=a.data_root.resolve();exe=a.binary.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
env={k:v for k,v in os.environ.items() if not k.startswith('ME1_')};env.update(ME1_REPLAY_DIAG='0',ME1_LIVE_CHAIN='1',ME1_VERIFY_MOVIE_DIRECT='1')
def run(name,args,e):
 log=out/(name+'.txt')
 with log.open('w') as f:r=subprocess.run([str(exe),*map(str,args)],cwd=root,env=e,stdout=f,stderr=subprocess.STDOUT)
 text=log.read_text();assert r.returncode==0,(name,r.returncode,text[-2000:]);return text
caps=[root/f'out/jobdump/run-20261121-menu2/flip_{n}.me1cap' for n in (1686,1792,2066,2268)]+[root/f'out/jobdump/run-20261121-padfix3/flip_{n}.me1cap' for n in (1700,2500,4000,1700)]+[root/f'out/jobdump/run-20261122-movie/flip_{n:03}.me1cap' for n in range(1,9)]
package=out/'current-pc.me1spk';generation=env|{'ME1_SHADER_EXPORT':str(package)}
t=(out/'generation.txt').read_text() if a.reuse else run('generation',['--job-seq',*caps],generation)
hashes=lambda t:re.findall(r'frame_hash=([a-f0-9]+)',t)
assert len(hashes(t))==16 and hashes(t)==hashes((root/'out/shader-package-check/generate.txt').read_text())
print('REGRESSION_PASS reference_images=16',flush=True)
result={'exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'package_sha256':hashlib.sha256(package.read_bytes()).hexdigest(),'regression_hashes':hashes(t),'budgets':{}}
if a.reuse:
 previous=json.loads((out/'results.json').read_text())
 assert previous['exe_sha256']==result['exe_sha256'] and previous['package_sha256']==result['package_sha256'] and previous['regression_hashes']==result['regression_hashes']
 result=previous
for budget in a.budgets:
 name=f'budget-{budget}';e=env|{'ME1_TEXTURE_CACHE_MIB':str(budget),'ME1_SHADER_PACKAGE':str(package),'ME1_SHADER_NO_COMPILE':'1','ME1_PIPELINE_VERIFY_PREFIX':str(out/(name+'-'))}
 t=run(name,['--pipeline-bench',caps[0],caps[3]],e)
 assert 'SHADER_PACKAGE compiles=0 ' in t and 'PIPELINE_RECREATE_PASS' in t
 def records(prefix):return [{k:int(v) for k,v in re.findall(r'(\w+)=(\d+)',l)} for l in t.splitlines() if l.startswith(prefix+' ')]
 samples=records('TEXTURE_SAMPLE');times=records('TEXTURE_TIME');phases=records('PIPELINE_PHASE');released=records('TEXTURE_RELEASED')
 assert len(samples)==len(times)==30 and len(phases)==330 and len(released)==1
 for s,clock in zip(samples,times):
  assert s['resident']<=s['budget']==budget*1048576
  assert s['gpu_allocated']-s['gpu_freed']==s['gpu_live'] and s['allocations']-s['frees']>=0
  assert s['resident']==s['gpu_live']+s['source_live'],s # staging/transients gone at job completion
  pp=[p for p in phases if p['index']==s['index']]
  assert sum(p['wall_ns'] for p in pp)==clock['wall_ns'] and sum(p['cpu_ns'] for p in pp)==clock['cpu_ns']
  assert clock['readback']==0 and clock['cpu_valid']==1
 assert released[0]['gpu_live']==released[0]['source_live']==released[0]['resident']==0
 assert released[0]['gpu_allocated']==released[0]['gpu_freed'] and released[0]['allocations']==released[0]['frees']
 expected=['24bb41c02ded92f440231dec5a01bf9e83cff297654419cd77ab7cdfa2aa3399','e23fbc937dd336bafeeb16d68bd922e4765f94c8616062073b3a3e85ad5db1bd']
 assert re.findall(r'PIPELINE_IMAGE capture=\d+ hash=([a-f0-9]+)',t)==expected
 comparisons=[]
 for index,flip in enumerate((1686,2268)):
  actual=list(out.glob(f'{name}-{index}-*.ppm'));assert actual
  for image in actual:
   suffix=image.name[len(f'{name}-{index}-'):];ref=root/f'out/upload-batch-check/wide{flip}-final-before-{suffix}'
   assert ref.is_file() and image.read_bytes()==ref.read_bytes(),str(image)
   comparisons.append({'name':image.name,'sha256':hashlib.sha256(image.read_bytes()).hexdigest()})
 warm=times[6:];delta={k:samples[-1][k]-samples[5][k] for k in ['hits','uploads','upload_bytes','allocations','frees','gpu_allocated','gpu_freed','evictions']}
 result['budgets'][str(budget)]={'samples':samples,'times':times,'warm_delta_24_jobs':delta,'warm_median_wall_ms':statistics.median(c['wall_ns'] for c in warm)/1e6,'warm_median_cpu_ms':statistics.median(c['cpu_ns'] for c in warm)/1e6,'released':released[0],'images':comparisons}
 (out/'results.json').write_text(json.dumps(result,indent=2)+'\n')
 print(name,'PASS',delta,'retained',samples[-1]['resident'],'peak',samples[-1]['peak'],flush=True)
# Configuration rejection happens before opening the job input or creating Vulkan resources.
for setting in ['-1','4097','1x','18446744073709551616']:
 e=env|{'ME1_TEXTURE_CACHE_MIB':setting};r=subprocess.run([str(exe),'--job-seq','missing.me1cap'],cwd=root,env=e,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
 assert r.returncode and 'invalid texture cache MiB' in r.stdout,(setting,r.stdout)
print('TEXTURE_BUDGET_PC_PASS',flush=True)
