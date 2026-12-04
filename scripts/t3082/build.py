"""Build the sole changed HUD unit from a committed remote-verified source tree."""
from pathlib import Path
import subprocess,sys,json,tarfile,io,shutil
repo=Path('/mnt/v/masseffect/me1-sw2');g=['git','--git-dir='+str(repo/'.git')]
c=subprocess.check_output(g+['rev-parse',sys.argv[1]],text=True).strip()
remote=subprocess.check_output(g+['ls-remote','origin','refs/heads/entrega/3082-hud-capture'],text=True).strip();assert remote.split()[0]==c
b=Path('/tmp/me1-build/t3082-switch');r=b/'source';o=repo/'out/t3082';r.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
for path in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(path).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',c,'runtime/switch/source','runtime/bare','scripts/t2538','scripts/t1987']))) as t:t.extractall(r,filter='data')
template=json.loads((repo/'out/t2278-menu/lift_overlay.compile.json').read_text())
cmd=[v.replace('/mnt/v/masseffect/me1-sw2/out/t2278-menu/source',str(r)).replace('/tmp/me1-build/t2278',str(b)) for v in template['command']]
for flag,val in [('-c',str(r/'runtime/switch/source/lift_overlay.c')),('-o',str(b/'objects/lift_overlay.o')),('-MF',str(b/'objects/lift_overlay.d'))]:cmd[cmd.index(flag)+1]=val
(b/'objects').mkdir(exist_ok=True)
recipe=dict(task='T3082',source_commit=c,source_repo=str(repo),remote=remote,units=[dict(unit='lift_overlay.o',command=cmd)])
(o/'recipe.json').write_text(json.dumps(recipe,indent=2))
s=(r/'scripts/t2538/build.py').read_text().replace('out/t2538','out/t3082').replace('/tmp/me1-build/t2538',str(b));exec(compile(s,'build','exec'))
