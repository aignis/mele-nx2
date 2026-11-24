#!/usr/bin/env python3
"""Execute the already-linked host GPU bank independently of metadata validators."""
from pathlib import Path
import hashlib,json,os,re,resource,subprocess,sys
root=Path(sys.argv[1]);run=root/'run';run.mkdir(exist_ok=False);(run/'user-data').mkdir();(run/'sdmc:/me1').mkdir(parents=True)
layer=Path('/home/icasula/e3-bink-diag-20261124/bankfix-20261124-0556/validation-layer/usr')
env=dict(os.environ,VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH=str(layer/'share/vulkan/explicit_layer.d'),LD_LIBRARY_PATH=str(layer/'lib/x86_64-linux-gnu')+':'+os.environ.get('LD_LIBRARY_PATH',''),XDG_DATA_HOME=str(run/'user-data'),SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1')
elf=root/'native/t8-gc-g3-unique-buffer'
cmd=['xvfb-run','-a','-e',str(run/'xvfb.log'),'-s','-screen 0 1280x720x24 -extension GLX',str(elf)]
def limits():resource.setrlimit(resource.RLIMIT_CORE,(0,0))
p=subprocess.run(cmd,cwd=run,env=env,capture_output=True,text=True,timeout=300,preexec_fn=limits)
text=p.stdout+p.stderr;(root/'run.log').write_text(text)
vuids=sorted(set(re.findall(r'VUID-[A-Za-z0-9-]+',text)));new=[v for v in vuids if v!='VUID-VkDeviceCreateInfo-pNext-pNext']
result=dict(gpu_bank_pass=p.returncode==0 and 'T8_G3_PASS' in text and not new,returncode=p.returncode,vuids=vuids,new_vuids=new,elf_sha256=hashlib.sha256(elf.read_bytes()).hexdigest(),command=cmd,scope='Host real VMA/G3 GPU/SlotVector test only. Link-inventory verification is separate.')
(root/'gpu-bank-results.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2));assert result['gpu_bank_pass']
