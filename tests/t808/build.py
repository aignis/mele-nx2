#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,os,hashlib,shutil
r=Path(__file__).resolve().parents[2];o=r/'out/t808/switch';o.mkdir(parents=True,exist_ok=True)
src=Path('/home/icasula/e2-t735-nro70-audio-observable/out/codex-imports/final/import_map.h');dst=r/'out/codex-imports/final/import_map.h';dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
env=dict(os.environ,DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64');env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
b=o/'build-runtime-lift-gfx';b.mkdir(exist_ok=True)
cmd=['make','-B','-C',str(b),'-f',str(r/'runtime/switch/Makefile.runtime-lift-gfx'),'TOPDIR='+str(r/'runtime/switch'),'ROOT='+str(r),'BARE_ROOT='+str(r),'VPATH='+str(r/'runtime/switch/source'),'DEPSDIR='+str(b),'GFX_BACKEND=videocore','IO_HLE=1','ME1_AUDIO=1','ME1_NATIVE_2CORE=1','NORING=1','DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1','lift_dispatch.o','lift_videoout.o']
(o/'command.json').write_text(json.dumps(cmd,indent=2))
with (o/'build.log').open('w') as f:p=subprocess.run(cmd,env=env,stdout=f,stderr=f)
assert p.returncode==0,o/'build.log'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
objects=[]
for n in ['lift_dispatch','lift_videoout']:
 obj=b/(n+'.o');dep=b/(n+'.d');assert dep.is_file();objects.append({'object':str(obj),'sha256':sha(obj),'depfile':str(dep)})
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(b/'lift_dispatch.o')],text=True);assert 'lift_videoout_dispatch_classified' in nm
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ld','-r',str(b/'lift_dispatch.o'),str(b/'lift_videoout.o'),'-o',str(o/'pair.o')];subprocess.run(cmd,check=True)
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(o/'pair.o')],text=True);assert any(l.split()[-2:]==['T','lift_videoout_dispatch_classified'] for l in nm.splitlines())
(o/'objects.json').write_text(json.dumps({'base':'3e9e0ba6','objects':objects,'single_source_tree':str(r),'import_header_sha256':sha(src),'NRO':False,'toolchain':subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc','--version'],text=True).splitlines()[0]},indent=2));print('SWITCH_UNIFORM_PAIR_PASS')
