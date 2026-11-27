from pathlib import Path
import os,subprocess,json,re
bank=Path('/home/icasula/e1-t427-pc-bank/t484');results=[]
for variant in ['before','after']:
 b=bank/variant
 for sex in ['male','female']:
  d=b/(sex+'-verified');d.mkdir(exist_ok=True);(d/'userdata').mkdir(exist_ok=True)
  e=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(d/'userdata'))
  with (d/'run.log').open('w') as f:r=subprocess.run(['xvfb-run','-a',str(b/'replay'),'/home/icasula/e3-t130-bank/renders/'+('selector-current' if sex=='male' else 'shepard-female')+'/manifest.json','0x56420000'],cwd=d,env=e,stdout=f,stderr=f,timeout=180)
  log=(d/'run.log').read_text();metrics=re.findall(r'T484 rt_reuploads=(\d+) bytes_hashed=(\d+) scan_ns=(\d+) frames=(\d+)',log)
  print(variant,sex,r.returncode,metrics,flush=True);results.append(dict(variant=variant,sex=sex,rc=r.returncode,metrics=metrics))
for result in results:
 assert result['rc']==0 and len(result['metrics'])==1,result
for sex in ['male','female']:
 before=bank/'before'/(sex+'-verified');after=bank/'after'/(sex+'-verified')
 assert (before/'present-0.rgba').read_bytes()==(after/'present-0.rgba').read_bytes()
 assert (before/'present-2.rgba').read_bytes()==(after/'present-2.rgba').read_bytes()
 assert (after/'present-0.rgba').read_bytes()==(after/'present-1.rgba').read_bytes()
 assert (before/'present-0.rgba').read_bytes()!=(before/'present-1.rgba').read_bytes()
(bank/'replay-results.json').write_text(json.dumps(results,indent=2))
