#!/usr/bin/env python3
"""Real lavapipe validation comparison against control 50; no Switch emulation."""
import json,os,subprocess,sys
from pathlib import Path
r=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
u=Path('/home/icasula/e3-t5-f952-20261123/upstream')
layer=Path('/home/icasula/e3-t507-tools/root/usr')
env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH=str(layer/'share/vulkan/explicit_layer.d'),LD_LIBRARY_PATH=str(layer/'lib/x86_64-linux-gnu'))
assert (layer/'lib/x86_64-linux-gnu/libVkLayer_khronos_validation.so').exists()
subprocess.run(['/home/icasula/e3-t480-tools/usr/bin/glslangValidator','-V','--target-env','vulkan1.2',str(r/'tests/t52/read.comp'),'-o',str(out/'read.spv')],check=True)
control=out/'control';control.mkdir()
(control/'t351_host_import.h').write_bytes(subprocess.check_output(['git','show','5b83b383:renderer/switch_videocore/diagnostics/t351_host_import.h'],cwd=r))
for name in ['before','after']:
 c=['g++','-std=c++20','-I'+str(control if name=='before' else r/'renderer/switch_videocore/diagnostics')]+['-I'+str(r/x) for x in ['renderer/switch_videocore/diagnostics','renderer/switch_videocore/include','runtime/switch/source']]+['-I'+str(u/'externals/vulkan-headers/include'),'-I'+str(u/'externals/vma/include'),str(r/'tests/t52/host_import.cpp'),'-ldl','-pthread','-o',str(out/name)]
 (out/(name+'-command.json')).write_text(json.dumps(c,indent=2))
 p=subprocess.run(c,capture_output=True,text=True);(out/(name+'-build.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
 p=subprocess.run([str(out/name),str(out/'read.spv')],env=env,capture_output=True,text=True);log=p.stdout+p.stderr;(out/(name+'.log')).write_text(log)
 assert p.returncode==0,log
 assert 'BDA_GPU_READ_PASS' in log and 'requiresDedicated=0' in log,log
 if name=='before':assert 'VUID-VkMemoryAllocateInfo-pNext-02806' in log,log
 else:assert 'VUID-' not in log and 'Validation Error' not in log,log
 print(name,'BIND_AND_BDA_PASS',flush=True)
(out/'environment.json').write_text(json.dumps({k:env[k] for k in ['VK_DRIVER_FILES','VK_INSTANCE_LAYERS','VK_LAYER_PATH','LD_LIBRARY_PATH']},indent=2))
print('BEFORE_VUID_02806_AFTER_ZERO_VUID_PASS; PC 4 MiB only, not Switch physical validation')
