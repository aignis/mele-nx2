"""Compile scene reader units only, with generated object receipts."""
from pathlib import Path
import subprocess,sys,json,tarfile,io,shutil,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');g=['git','--git-dir='+str(R/'.git')];c=subprocess.check_output(g+['rev-parse',sys.argv[1]],text=True).strip();remote=subprocess.check_output(g+['ls-remote','origin','refs/heads/e1/t3170-scene-mark'],text=True).strip();assert remote.split()[0]==c
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
B=Path('/tmp/me1-build/t3170-switch');S=B/'source';O=R/'out/t3170-build';S.mkdir(parents=True,exist_ok=True);O.mkdir(exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',c,'runtime/switch/source','scripts/t1987','scripts/t2538'])))as t:t.extractall(S,filter='data')
templates=json.loads((R/'out/t3117/recipe.json').read_text())['units'];units=[]
for name,index in [('lift_calibration.o',0),('lift_scene_observe.o',0),('lift_scene_switch.o',1)]:
 cmd=[x.replace('/tmp/me1-build/t3117/source',str(S))for x in templates[index]['command']]
 for flag,value in [('-c',str(S/'runtime/switch/source'/name.replace('.o','.c'))),('-o',str(B/'objects'/name)),('-MF',str(B/'objects'/(name+'.d')))]:cmd[cmd.index(flag)+1]=value
 units.append(dict(unit=name,command=cmd))
if len(sys.argv)>2:units=[u for u in units if u['unit'] in sys.argv[2:]]
recipe=dict(task='T3170',source_repo=str(R),source_commit=c,remote=remote,units=units,generated_layout=dict(path=str(R/'out/t2734/cal_layout.h'),sha256=hashlib.sha256((R/'out/t2734/cal_layout.h').read_bytes()).hexdigest(),origin='T2734 layout.py; inherited generated anchors; not a new game-image hash accreditation'))
(O/'recipe.json').write_text(json.dumps(recipe,indent=2));s=(S/'scripts/t2538/build.py').read_text().replace('out/t2538',str(O.relative_to(R))).replace('/tmp/me1-build/t2538',str(B));exec(compile(s,'targeted-build','exec'))
