"""Compare fresh same-binary controls; per-process ASLR toggle only if needed."""
from pathlib import Path
import argparse,hashlib,json,os,subprocess
p=argparse.ArgumentParser()
for key in ['executable','manifest','output']:p.add_argument('--'+key,type=Path,required=True)
a=p.parse_args();a.output.mkdir(parents=True,exist_ok=False)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while data:=f.read(4*1024*1024):h.update(data)
 return h.hexdigest()
exe=a.executable.resolve();exe_hash=sha(exe);manifest=json.loads(a.manifest.read_text());capture=Path(manifest['capture']);assert sha(capture)==manifest['sha256']
base_env=os.environ.copy()
for key in list(base_env):
 if key.startswith(('ME1_','T8_','T235_','T413_','LP_','VK_')) or key=='LD_PRELOAD':base_env.pop(key)
base_env.update(VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',ME1_FPS_HUD='0')
summary={'exe':str(exe),'exe_sha256':exe_hash,'manifest':str(a.manifest.resolve()),'manifest_sha256':sha(a.manifest),'capture':str(capture),'capture_sha256':manifest['sha256'],'configuration_environment':{k:v for k,v in base_env.items() if k.startswith(('VK_','LP_','SDL_','ME1_'))},'runs':[],'comparisons':[],'old_control_excluded':True}
def save():(a.output/'result.json').write_text(json.dumps(summary,indent=2)+'\n')
def run(name,no_aslr):
 out=a.output/name;out.mkdir();user=out/'userdata';user.mkdir()
 env=dict(base_env,ME1_T8_CACHE_DIR=str(out/'cache'),XDG_DATA_HOME=str(user))
 cmd=['xvfb-run','-a']+(['setarch','x86_64','-R'] if no_aslr else [])+[str(exe),str(a.manifest),'0x56420000']
 with (out/'run.log').open('w') as log:res=subprocess.run(cmd,cwd=out,env=env,stdout=log,stderr=log,timeout=180)
 assert res.returncode==0 and sha(exe)==exe_hash
 images=[]
 for f in sorted(out.glob('*.rgba')):
  meta=json.loads(f.with_suffix('.json').read_text());assert f.stat().st_size==1920*1080*4
  images.append({'path':str(f.resolve()),'width':meta['width'],'height':meta['height'],'bytes':f.stat().st_size,'sha256':sha(f)})
 assert len(images)==3 and len({x['sha256'] for x in images})==1
 log=(out/'run.log').read_text(errors='replace');row={'name':name,'aslr_disabled':no_aslr,'command':cmd,'images':images,'translations':log.count('T235_TRANSLATE'),'environment':{k:v for k,v in env.items() if k.startswith(('VK_','LP_','SDL_','ME1_','XDG_'))}};summary['runs'].append(row);save();return row
for no_aslr in [False,True]:
 mode='aslr-off' if no_aslr else 'default'
 if no_aslr:
  check=subprocess.run(['setarch','x86_64','-R','/usr/bin/true'],capture_output=True,text=True,timeout=5)
  summary['aslr_capability']={'rc':check.returncode,'stderr':check.stderr};save()
  if check.returncode:summary['status']='ASLR toggle unavailable; default controls differ';save();break
 left=run(mode+'-control-1',no_aslr);right=run(mode+'-control-2',no_aslr)
 aa=Path(left['images'][0]['path']).read_bytes();bb=Path(right['images'][0]['path']).read_bytes();diff=[i for i in range(0,len(aa),4) if aa[i:i+4]!=bb[i:i+4]]
 row={'configuration':mode,'equal_bytes':aa==bb,'different_pixels':len(diff),'max_channel_delta':max((abs(aa[i+j]-bb[i+j]) for i in diff for j in range(4)),default=0)};summary['comparisons'].append(row);save();print(row,flush=True)
 if aa==bb:summary['status']='repeatable';summary['selected_configuration']=mode;save();break
else:summary['status']='both configurations differ; draw-level diagnosis required';save()
print(summary['status'],flush=True)
