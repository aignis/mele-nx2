"""Freeze exact F4 plus isolated binding delta; select all header consumers from archived depfiles."""
from pathlib import Path
import subprocess,sys,tarfile,io,json,hashlib,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/t2562');O.mkdir(exist_ok=True);W=Path('/tmp/me1-build/t2562');R=W/'source';R.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];commit=subprocess.check_output(G+['rev-parse',sys.argv[1]],text=True).strip()
changed=subprocess.check_output(G+['diff','--name-only','50623881',commit,'--','renderer/base133'],text=True).splitlines()
assert len(changed)==4,changed
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',commit,'renderer/base133','scripts/t1987']))) as t:t.extractall(R,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=R/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/'renderer/base133/base'/gp,p)
# Existing complete consumer scan is independent of historical source revisions;
# re-discover actual dependencies during build against this frozen F4 snapshot.
scan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1958-rebuild/final-unit-results.json').read_text())['units']
hs=['texture_cache/texture_cache.h']
wanted={x['member'] for x in scan if x['group']=='renderer' and any(any(z.endswith(h) for h in hs) for z in x['compiler_dependency_paths'])}
recipe=json.loads(subprocess.check_output(G+['show',commit+':metadata/tasks/T2181/recipe.json']))
# Complete original compiler commands for consumers absent from T2181 targeted recipe.
known={x['unit'] for x in recipe['units']}
template=next(x for x in recipe['units'] if x['unit']=='src__video_core__texture_cache__texture_cache.cpp.o')
for name in sorted(wanted-known):
 cmd=template['command'].copy()
 source_name=name.split('__')[-1][:-2]
 matches=list((R/'renderer/base133').rglob(source_name))
 assert len(matches)==1,(name,matches)
 cmd[cmd.index('-c')+1]=str(matches[0]).replace(str(R),'/mnt/v/masseffect/me1-sw2/out/t2181-f2/source')
 for flag in ['-o','-MF']:
  old=Path(cmd[cmd.index(flag)+1]);cmd[cmd.index(flag)+1]=str(old.with_name(name+('.d' if flag=='-MF' else '')))
 recipe['units'].append(dict(unit=name,command=cmd))
units=[]
for u in recipe['units']:
 if u['unit'] not in wanted:continue
 cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2181-f2/source',str(R)).replace('/tmp/me1-build/t2181',str(W)) for x in u['command']]
 for flag in ['-o','-MF']:Path(cmd[cmd.index(flag)+1]).parent.mkdir(parents=True,exist_ok=True)
 units.append(dict(unit=u['unit'],command=cmd))
assert {u['unit'] for u in units}==wanted
(O/'recipe.json').write_text(json.dumps(dict(task='T2562',source_repo='/mnt/v/masseffect/me1-sw2',source_commit=commit,baseline='506238816c9fae32768354fa0b1a5591f562cff0',changed=changed,units=units),indent=2)+'\n')
# build.py expects source below output; point it at this temporary frozen snapshot.
print('PASS frozen coherent snapshot',commit,'consumers',sorted(wanted))

