#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,shutil,subprocess,os
r=Path(__file__).resolve().parents[1];o=r/'out/t805'
manifest=Path('/home/icasula/e3-t805-indirect75/out/t793/switch/objects.json')
objects=json.loads(manifest.read_text())['objects']
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=r/'runtime/switch/build-75-indirect-ME1'
b.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
if not (b/'lift_dispatch.o').exists():
 base=Path('/home/icasula/e2-t735-nro70-audio-observable/runtime/switch/build-70-audio-observable-ME1')
 for p in base.iterdir():
  if p.is_file() and p.suffix not in ['.elf','.map','.nro']:shutil.copy2(p,b/p.name)
 for n in ['lift-gen','codex-imports','pd3-gen']:
  shutil.copytree(Path('/home/icasula/e2-integration-me1/out')/n,r/'out'/n,dirs_exist_ok=True)

selected=[x for x in objects if x['variant'] in ['common','candidate']]
for x in objects:
 assert sha(Path(x['object']))==x['sha256']
for x in selected:
 p=Path(x['object']);shutil.copy2(p,b/p.name);shutil.copy2(p.with_suffix('.d'),b/p.with_suffix('.d').name)
env=os.environ.copy();env.update(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64',MALLOC_ARENA_MAX='2')
env['PATH']='/opt/devkitpro/tools/bin:/opt/devkitpro/devkitA64/bin:'+env['PATH']
# Restore every inherited70 object: earlier failed attempts may have rebuilt generated shims.
base=Path('/home/icasula/e2-t735-nro70-audio-observable/runtime/switch/build-70-audio-observable-ME1')
names={Path(x['object']).name for x in selected}
for p in base.glob('*.o'):
 if p.name not in names:shutil.copy2(p,b/p.name)
make_override='MAKE=make '+' '.join('-o '+p.name for p in sorted(b.glob('*.o')))
inherited={p.name:sha(p) for p in b.glob('*.o') if p.name not in names}

# Remove only link products in this task's build, force a new complete link.
for p in [b/'75-indirect-ME1-nx2.elf',r/'runtime/switch/75-indirect-ME1.elf',r/'runtime/switch/75-indirect-ME1.nro']:
 p.unlink(missing_ok=True)
cmd=['make',make_override,'-f','Makefile.runtime-lift','-j2','GFX=1','GFX_BACKEND=videocore','GFX_TARGET=75-indirect-ME1','ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','INDIRECT_CACHE_FLAGS=-DLIFT_INDIRECT_ROW_CACHE','DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1','VIDEOCORE_LIB=/home/icasula/e2-integration-me1/out/nro54-library/libshadps4_videocore_sw2.a','SWITCH_CORPUS_RSP=/home/icasula/e1-t22-two-core-evidence/switch-corpus.rsp']
before={Path(x['object']).name:dict(sha256=sha(b/Path(x['object']).name),mtime_ns=(b/Path(x['object']).name).stat().st_mtime_ns) for x in selected}
for x in selected:assert before[Path(x['object']).name]['sha256']==x['sha256']
(o/'before-final.json').write_text(json.dumps(before,indent=2))
(o/'link-command.json').write_text(json.dumps(dict(cmd=cmd,environment={k:env[k] for k in ['DEVKITPRO','DEVKITA64','PATH','MALLOC_ARENA_MAX']}),indent=2))
with (o/'build-exact.log').open('w') as f:subprocess.run(cmd,cwd=r/'runtime/switch',env=env,stdout=f,stderr=f,check=True)
for x in selected:assert sha(b/Path(x['object']).name)==x['sha256']
after={n:dict(sha256=sha(b/n),mtime_ns=(b/n).stat().st_mtime_ns) for n in before}
(o/'after-final.json').write_text(json.dumps(after,indent=2))
assert before==after
assert inherited=={n:sha(b/n) for n in inherited}
(o/'inherited.json').write_text(json.dumps(inherited,indent=2))
(o/'installed.json').write_text(json.dumps(selected,indent=2))
print('CLEAN_LINK_EXACT_OBJECTS_PASS')
