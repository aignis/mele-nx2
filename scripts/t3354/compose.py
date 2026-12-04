"""Relink a frozen validated selection without rebuilding/copying its archive.
Example: python3 scripts/t3354/compose.py --selection /mnt/v/masseffect/me1-sw2/out/t3336/link-selection.json --task t3354
A new composition must supply its own final selection and dependency gate first.
"""
import argparse,copy,hashlib,json,os,re,shlex,shutil,subprocess,time
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2]
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=argparse.ArgumentParser();p.add_argument('--selection',type=Path,required=True);p.add_argument('--task',required=True);a=p.parse_args()
assert re.fullmatch(r't\d+',a.task) and a.task!='t3336'
O=R/'out'/a.task;B=Path('/mnt/v/masseffect/build')/a.task
assert not (O/'delivery.json').exists(),'Do not overwrite an existing delivery'
for root in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(root).free>40*1024**3
O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
s=load(a.selection);assert not s.get('stage'),'Only finalized selections accepted'
assert s.get('dependency_gate'),'Final dependency gate required'
gate=load(s['dependency_gate']);assert not gate['rebuild']
# Preserve source attribution of the frozen binary; never substitute checkout HEAD.
original=copy.deepcopy(s);assert s['source_commit']
checks={**s['selected']['switch'],s['archive']['archive']:s['archive']['archive_sha256']}
for path,h in checks.items():assert sha(path)==h,path
cmd=s['commands']['switch'][:];cmd[cmd.index('-o')+1]=str(B/'switch.elf')
cmd=[('-Wl,-Map,'+str(B/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
s['commands']['switch']=cmd
assert s['selected']==original['selected'] and s['objects']==original['objects'] and s['archive']==original['archive']
(O/'link-selection.json').write_text(json.dumps(s,indent=2));(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env'])
start=time.monotonic();result=subprocess.run(['sh',str(O/'run-link.sh')],capture_output=True,text=True);(O/'link.log').write_text(result.stdout+result.stderr);assert result.returncode==0,result.stderr[-3000:]
# Retain the established map/load check, libgcc patch, elf2nro and check_nro recipe.
recipe=W/'scripts/t3232/package.py';text=recipe.read_text().replace('t3232',a.task).replace('T3158-T3232-ME1.nro',a.task.upper()+'-REPLAY-ME1.nro')
exec(compile(text,str(recipe),'exec'),dict(__file__=str(W/'scripts/t3354/compose.py')))
d=load(O/'delivery.json');d.update(binary_source_commit=s['source_commit'],selection=str(O/'link-selection.json'),selection_sha256=sha(O/'link-selection.json'),replayed_selection=str(a.selection),replayed_selection_sha256=sha(a.selection),complete=False,global_pass=False,ISA='PENDING_FOR_NEW_SHA',review='PENDING_FOR_NEW_SHA')
(O/'delivery.json').write_text(json.dumps(d,indent=2))
(O/'equivalence.json').write_text(json.dumps(dict(selection_equal=True,object_rows_equal=True,archive_equal=True,archive_copy_bytes_avoided=Path(s['archive']['archive']).stat().st_size,archive_repack_avoided=True,compiled_objects=0,elapsed_seconds=time.monotonic()-start,source_commit=s['source_commit'],recipe=str(recipe),recipe_sha256=sha(recipe),limits=['Frozen selection replay only; no new runtime coverage or physical scene identification.','Final review, ISA and QEMU gates remain separate; no old approval transferred.']),indent=2))
print('PASS frozen selection relink/package; no archive copy/repack; delivery gates remain separate')
