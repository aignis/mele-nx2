#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,shutil,subprocess,os
r=Path(__file__).resolve().parents[1];o=r/'out/t797';o.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e2-t735-nro70-audio-observable/runtime/switch/build-70-audio-observable-ME1')
b=r/'runtime/switch/build-74-pf-ME1';b.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
for p in base.iterdir():
 if p.is_file() and p.suffix not in ['.elf','.map','.nro']:shutil.copy2(p,b/p.name)
for n in ['lift-gen','codex-imports','pd3-gen']:
 shutil.copytree(Path('/home/icasula/e2-t735-nro70-audio-observable/out')/n,r/'out'/n,dirs_exist_ok=True)
rsp='/home/icasula/e1-t796-pf/out/t796/switch-corpus.rsp'
subprocess.run(['python3',str(r/'scripts/t797_check_pf_corpus.py'),rsp],check=True)
paths=[*b.glob('*.o'),*[Path(x) for x in Path(rsp).read_text().splitlines()]]
snap=lambda:{str(p):dict(sha256=sha(p),mtime_ns=p.stat().st_mtime_ns) for p in paths}
before=snap();(o/'before.json').write_text(json.dumps(before,indent=2))
env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64',MALLOC_ARENA_MAX='2');env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
override='MAKE=make '+' '.join('-o '+p.name for p in sorted(b.glob('*.o')))
cmd=['make',override,'-f','Makefile.runtime-lift','-j2','GFX=1','GFX_BACKEND=videocore','GFX_TARGET=74-pf-ME1','ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1','VIDEOCORE_LIB=/home/icasula/e2-integration-me1/out/nro54-library/libshadps4_videocore_sw2.a','SWITCH_CORPUS_RSP='+rsp,'CORPUS_CHECKER='+str(r/'scripts/t797_check_pf_corpus.py')]
for p in [r/'runtime/switch/74-pf-ME1.elf',r/'runtime/switch/74-pf-ME1.nro',b/'74-pf-ME1-nx2.elf']:p.unlink(missing_ok=True)
(o/'command.json').write_text(json.dumps(dict(cmd=cmd,environment={k:env[k] for k in ['DEVKITPRO','DEVKITA64','PATH','MALLOC_ARENA_MAX']}),indent=2))
with (o/'build.log').open('w') as f:subprocess.run(cmd,cwd=r/'runtime/switch',env=env,stdout=f,stderr=f,check=True)
after=snap();(o/'after.json').write_text(json.dumps(after,indent=2));assert before==after
subprocess.run(['python3',str(r/'scripts/t797_check_pf_corpus.py'),rsp],check=True)
print('CLEAN_LINK_EXACT70_RUNTIME_AND_PF_CORPUS_PASS')
