#!/usr/bin/env python3
"""Base54 ABI tree; build every new EOS-header consumer from one overlay."""
from pathlib import Path
import shutil,json,subprocess,concurrent.futures,sys,hashlib
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'scripts'))
from t662_eos_overlay import transform as eos
from t63_submit_overlay import transform as gate
def transform(s):return gate(eos(s))
out=r/'out/t63'/('switch-final' if len(sys.argv)<2 else sys.argv[1]);out.mkdir(parents=True,exist_ok=False)
base=Path('/home/icasula/e3-t529-nro49-build');tree=out/'tree'
shutil.copytree(base/'tree',tree,symlinks=True,ignore=shutil.ignore_patterns('src'))
for source in ['nro32/src','include','diagnostics']:
 shutil.copytree(r/'renderer/switch_videocore'/source,tree,dirs_exist_ok=True)
(tree/'src').symlink_to('.')
shutil.copyfile(r/'runtime/switch/source/ouncevk_channel_tap.h',tree/'ouncevk_channel_tap.h')
for directory in ['renderer/switch_videocore/diagnostics','runtime/switch/source','renderer/switch_videocore/abi']:
 shutil.copytree(r/directory,tree/directory,dirs_exist_ok=True)
p=tree/'video_core/amdgpu/liverpool.cpp';p.write_text(transform(p.read_text()))
# New header consumers: Liverpool, backend overlay bridge, fatal snapshot writer.
jobs=[]
for key,template,src in [
 ('liverpool','src__video_core__amdgpu__liverpool.cpp.o','video_core/amdgpu/liverpool.cpp'),
 ('master','src__video_core__renderer_vulkan__vk_scheduler.cpp.o','video_core/renderer_vulkan/vk_master_semaphore.cpp'),
 ('scheduler','src__video_core__renderer_vulkan__vk_scheduler.cpp.o','video_core/renderer_vulkan/vk_scheduler.cpp'),
 ('backend','backend.cpp.o','renderer/switch_videocore/abi/backend.cpp'),
 ('oom','src__video_core__renderer_vulkan__vk_scheduler.cpp.o','renderer/switch_videocore/diagnostics/t8_oom_diag.cpp'),
 ('diag','src__video_core__renderer_vulkan__vk_scheduler.cpp.o','renderer/switch_videocore/diagnostics/t8_diag_switches.cpp')]:
 cmd=json.loads((base/(template+'.json')).read_text());cmd=[x.replace(str(base/'tree'),str(tree)) for x in cmd]
 cmd[1:1]=['-DT577_ENABLE=1','-MD'];cmd[cmd.index('-c')+1]=str(tree/src);cmd[cmd.index('-o')+1]=str(out/(key+'.o'));cmd[cmd.index('-MF')+1]=str(out/(key+'.d'));jobs.append((key,cmd))
(out/'jobs.json').write_text(json.dumps(jobs,indent=2))
def go(job):
 name,cmd=job
 with (out/(name+'.log')).open('w') as log:p=subprocess.run(cmd,stdout=log,stderr=log)
 assert p.returncode==0,name
 deps=(out/(name+'.d')).read_text();assert str(base/'tree') not in deps
 assert ('t8_overlay_bridge.inc' if name=='backend' else 't63_submit_gate.h') in deps
 print(name,'PASS',flush=True)
 return {'name':name,'status':'PASS','sha256':hashlib.sha256((out/(name+'.o')).read_bytes()).hexdigest()}
results=list(concurrent.futures.ThreadPoolExecutor(2).map(go,jobs))
# Overlay runtime uses the same source tree; no runtime ABI headers changed.
c=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','-std=gnu11','-O2','-D__SWITCH__','-D_GNU_SOURCE','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-MD','-MF',str(out/'lift_overlay.d'),'-I/opt/devkitpro/libnx/include','-I/opt/devkitpro/libounce/include','-I'+str(tree/'runtime/switch/source'),'-c',str(tree/'runtime/switch/source/lift_overlay.c'),'-o',str(out/'lift_overlay.o')]
with (out/'runtime.log').open('w') as log:subprocess.run(c,stdout=log,stderr=log,check=True)
(out/'runtime-command.json').write_text(json.dumps(c,indent=2))
assert (out/'lift_overlay.d').exists();results.append({'name':'lift_overlay','status':'PASS','sha256':hashlib.sha256((out/'lift_overlay.o').read_bytes()).hexdigest()})
(out/'result.json').write_text(json.dumps(results,indent=2));print('T63 SWITCH UNIFORM PASS')

c[c.index('-c')+1]=str(tree/'runtime/switch/source/lift_session.c');c[c.index('-o')+1]=str(out/'lift_session.o');c[c.index('-MF')+1]=str(out/'lift_session.d')
with (out/'session.log').open('w') as log:subprocess.run(c,stdout=log,stderr=log,check=True)

results.append({'name':'lift_session','status':'PASS','sha256':hashlib.sha256((out/'lift_session.o').read_bytes()).hexdigest()})
(out/'result.json').write_text(json.dumps(results,indent=2));print('T63 ALL SWITCH OBJECTS PASS')
