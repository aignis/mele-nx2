#!/usr/bin/env python3
from pathlib import Path
import os,subprocess,json,hashlib
r=Path(__file__).resolve().parents[2];out=r/'out/t681/switch';b=out/'build-runtime-lift-gfx';b.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64',PATH='/opt/devkitpro/devkitA64/bin:'+env['PATH'])
objects=['sw_libc_shims.o','lift_hle_io.o','lift_audio3d.o','lift_sync.o','lift_audio_sw2.o','lift_audio_core.o','lift_audio_diag.o','lift_audio_session.o']
cmd=['make','-B','-C',str(b),'-f',str(r/'runtime/switch/Makefile.runtime-lift-gfx'),'TOPDIR='+str(r/'runtime/switch'),'ROOT='+str(r),'BARE_ROOT='+str(r),'VPATH='+str(r/'runtime/switch/source'),'DEPSDIR='+str(b),'GFX_BACKEND=videocore','IO_HLE=1','ME1_AUDIO=1','ME1_NATIVE_2CORE=1','DEFINES=-MD',*objects]
p=subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/'switch-build.log').write_text(p.stdout);(out/'switch-command.json').write_text(json.dumps(cmd,indent=2)+'\n');print(p.stdout);p.check_returncode()
for name in objects: assert (b/name).with_suffix('.d').exists()
assert 'sceAudio3d' in (b/'sw_libc_shims.c').read_text().split('static LiftMutex *service_lock')[1].split('#endif')[0]
(out/'switch-objects.json').write_text(json.dumps({n:hashlib.sha256((b/n).read_bytes()).hexdigest() for n in objects},indent=2)+'\n')
print('T681_SWITCH_UNIFORM_AUDIO_OBJECTS_PASS')
