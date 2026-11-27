#!/usr/bin/env python3
from pathlib import Path
import os,subprocess,json,hashlib
r=Path(__file__).resolve().parents[2];out=r/'out/t649';b=out/'build-runtime-lift-gfx';b.mkdir(parents=True,exist_ok=True)
env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64',PATH='/opt/devkitpro/devkitA64/bin:'+env['PATH'])
objects=['lift_overlay.o','lift_perf.o','runtime_lift.o','sw_libc_shims.o']
cmd=['make','-B','-C',str(b),'-f',str(r/'runtime/switch/Makefile.runtime-lift-gfx'),'TOPDIR='+str(r/'runtime/switch'),'ROOT='+str(r),'BARE_ROOT='+str(r),'VPATH='+str(r/'runtime/switch/source'),'DEPSDIR='+str(b),'GFX_BACKEND=videocore','IO_HLE=1','ME1_NATIVE_2CORE=1','DEFINES=-MD',*objects]
proc=subprocess.run(cmd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True);(out/'switch-build.log').write_text(proc.stdout);(out/'switch-command.json').write_text(json.dumps(cmd,indent=2)+'\n');print(proc.stdout);proc.check_returncode()
result={}
for name in objects:
 p=b/name;dep=p.with_suffix('.d');assert p.stat().st_size>0 and dep.exists()
 need='lift_resolution_config.h' if name=='sw_libc_shims.o' else 'lift_overlay.h'
 assert need in dep.read_text();result[name]={'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'depfile':str(dep)}
(out/'switch-objects.json').write_text(json.dumps(result,indent=2)+'\n');print('Switch objects and all header consumers: PASS')
