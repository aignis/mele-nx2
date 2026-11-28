#!/usr/bin/env python3
from pathlib import Path
import os,subprocess,json,hashlib,shutil
r=Path(__file__).resolve().parents[2];out=r/'out/t731/switch';b=out/'build-runtime-lift-gfx';b.mkdir(parents=True,exist_ok=True)
# Generated import declarations from the exact NRO64 source bank, read-only.
imports=Path('/home/icasula/e2-t66-nro66-audio/out/codex-imports/final/import_map.h')
dest=r/'out/codex-imports/final/import_map.h';dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(imports,dest)
(out/'generated-input.json').write_text(json.dumps(dict(source=str(imports),sha256=hashlib.sha256(imports.read_bytes()).hexdigest()),indent=2)+chr(10))
env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64',PATH='/opt/devkitpro/devkitA64/bin:'+env['PATH'])
objects=['lift_audio3d.o','lift_audio_sw2.o','lift_audio_diag.o','lift_audio_session.o','lift_dispatch.o','lift_hle_io.o']
cmd=['make','-B','-C',str(b),'-f',str(r/'runtime/switch/Makefile.runtime-lift-gfx'),'TOPDIR='+str(r/'runtime/switch'),'ROOT='+str(r),'BARE_ROOT='+str(r),'VPATH='+str(r/'runtime/switch/source'),'DEPSDIR='+str(b),'GFX_BACKEND=videocore','IO_HLE=1','ME1_AUDIO=1','ME1_NATIVE_2CORE=1','DEFINES=-MD -DME1_HOST_IMPORT_BUFFERS=1',*objects]
p=subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/'switch-build.log').write_text(p.stdout);(out/'switch-command.json').write_text(json.dumps(cmd,indent=2)+'\n');print(p.stdout);p.check_returncode()
# The six audio consumers retain the exact T710 flags copied into NRO68.
# lift_threads came from the NRO66/68 native six-core runtime, not that audio set.
# Preserve its scheduling/log/fast-HLE compile profile when adding the observer.
thread_cmd=cmd[:-len(objects)]+['T73_SIX_CORE=1','NORING=1','DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1','lift_threads.o']
p=subprocess.run(thread_cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
(out/'switch-threads-build.log').write_text(p.stdout)
(out/'switch-threads-command.json').write_text(json.dumps(thread_cmd,indent=2)+chr(10));p.check_returncode()
objects.append('lift_threads.o')
for name in objects: assert (b/name).with_suffix('.d').exists()
for name in ['lift_audio3d','lift_audio_sw2','lift_audio_diag']:
 deps=(b/(name+'.d')).read_text();assert str(r/'runtime/switch/source/lift_audio_cadence.h') in deps
assert str(r/'runtime/switch/source/lift_audio_cadence.inc') in (b/'lift_audio_diag.d').read_text()

(out/'switch-objects.json').write_text(json.dumps({n:hashlib.sha256((b/n).read_bytes()).hexdigest() for n in objects},indent=2)+'\n')
print('T710_SWITCH_UNIFORM_AUDIO_OBJECTS_PASS')
