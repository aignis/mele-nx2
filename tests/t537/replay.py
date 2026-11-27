from pathlib import Path
import subprocess,os,re,json
from collections import Counter
root=Path('/home/icasula/e1-t537-evidence/replay');root.mkdir(exist_ok=True)
env=os.environ.copy();env.update(VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH='/home/icasula/e3-t507-tools/root/usr/share/vulkan/explicit_layer.d',LD_LIBRARY_PATH='/home/icasula/e3-t507-tools/root/usr/lib/x86_64-linux-gnu',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11')
results=[]
for sex,fixture in [('male','selector-current'),('female','shepard-female')]:
 out=root/sex;(out/'userdata').mkdir(parents=True,exist_ok=True);env['XDG_DATA_HOME']=str(out/'userdata')
 with (out/'run.log').open('w') as log:
  r=subprocess.run(['timeout','240s','xvfb-run','-a','/home/icasula/e1-t537-evidence/pc/replay',f'/home/icasula/e3-t130-bank/renders/{fixture}/manifest.json','0x56420000'],cwd=out,env=env,stdout=log,stderr=subprocess.STDOUT)
 assert r.returncode==0,(sex,r.returncode)
 ref=Path('/home/icasula/e1-t427-pc-bank/t507/after')/(sex+'-verified')
 for i in range(3):
  a=(out/f'present-{i}.rgba').read_bytes();b=(ref/f'present-{i}.rgba').read_bytes();assert len(a)==len(b)==8294400
  diff=sum(x!=y for k in range(3) for x,y in zip(a[k::4],b[k::4]));assert diff==0,(sex,i,diff)
  results.append(dict(sex=sex,frame=i,diff_rgb_bytes=diff))
 text=(out/'run.log').read_text();assert 'Attached debugging tool: Khronos Validation Layer' in text
 vuids=lambda t:Counter(re.findall(r'Validation Error: \[ (VUID-[^\] ]+)',t))
 added=vuids(text)-vuids((ref/'run.log').read_text());assert not added,added
 print(sex,'PASS RGB=0 new VUID=0',flush=True)
(root/'results.json').write_text(json.dumps(results,indent=2))
