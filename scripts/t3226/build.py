from pathlib import Path
import sys,subprocess,json,tarfile,io,shutil
R=Path('/mnt/v/masseffect/me1-sw2');g=['git','--git-dir='+str(R/'.git')];c=subprocess.check_output(g+['rev-parse',sys.argv[1]],text=True).strip();remote=subprocess.check_output(g+['ls-remote','origin','refs/heads/e1/t3226-heap-lock'],text=True).strip();assert remote.split()[0]==c
B=Path('/tmp/me1-build/t3226-switch');S=B/'source';O=R/'out/t3226-build';S.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True);(B/'objects').mkdir(exist_ok=True)
for path in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(path).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',c,'runtime/switch/source','runtime/bare','scripts/t1987','scripts/t2538'])))as t:t.extractall(S,filter='data')
old=json.loads((R/'out/t2309-f3/lift_heap.o.receipt.json').read_text());cmd=[s.replace('/mnt/v/masseffect/me1-sw2/out/t2309-f3/source',str(S)).replace('/tmp/me1-build/t2309',str(B))for s in old['command']]
for flag,value in [('-c',str(S/'runtime/switch/source/lift_heap.c')),('-o',str(B/'objects/lift_heap.o')),('-MF',str(B/'objects/lift_heap.o.d'))]:cmd[cmd.index(flag)+1]=value
recipe=dict(task='T3226',source_repo=str(R),source_commit=c,remote=remote,units=[dict(unit='lift_heap.o',command=cmd)]);(O/'recipe.json').write_text(json.dumps(recipe,indent=2));script=(S/'scripts/t2538/build.py').read_text().replace('out/t2538','out/t3226-build').replace('/tmp/me1-build/t2538',str(B));exec(compile(script,'targeted-compile','exec'))
