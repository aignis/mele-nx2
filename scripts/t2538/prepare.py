"""Freeze exact F4 plus isolated binding delta; select all header consumers from archived depfiles."""
from pathlib import Path
import subprocess,sys,tarfile,io,json,hashlib,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/t2538');O.mkdir(parents=True,exist_ok=True);W=Path('/tmp/me1-build/t2538');R=W/'source';R.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git'];commit=sys.argv[1]
changed=subprocess.check_output(G+['diff','--name-only','50623881',commit,'--','renderer/base133'],text=True).splitlines()
assert set(changed)=={'renderer/base133/layers/01/backend.cpp','renderer/base133/layers/09/liverpool.cpp','renderer/base133/layers/01/t2538_indirect_owner.h'},changed
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',commit,'renderer/base133','scripts/t1987','scripts/t2512','scripts/t2004/worker_bank.py','scripts/t2538']))) as t:t.extractall(R,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=R/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/'renderer/base133/base'/gp,p)
# No class headers/layouts change. Only the two units include the new owner header.
wanted={'backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o'}
recipe=json.loads(subprocess.check_output(G+['show',commit+':metadata/tasks/T2181/recipe.json']))
units=[]
for u in recipe['units']:
 if u['unit'] not in wanted:continue
 cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2181-f2/source',str(R)).replace('/tmp/me1-build/t2181',str(W)) for x in u['command']]
 cmd.insert(1,'-I'+str(R/'renderer/base133/layers/01'))
 for flag in ['-o','-MF']:Path(cmd[cmd.index(flag)+1]).parent.mkdir(parents=True,exist_ok=True)
 units.append(dict(unit=u['unit'],command=cmd))
assert {u['unit'] for u in units}==wanted
(O/'recipe.json').write_text(json.dumps(dict(task='T2538',source_repo='/mnt/v/masseffect/me1-sw2',source_commit=commit,baseline='506238816c9fae32768354fa0b1a5591f562cff0',changed=changed,units=units),indent=2)+'\n')
# build.py expects source below output; point it at this temporary frozen snapshot.
print('PASS frozen coherent snapshot',commit,'consumers',sorted(wanted))
