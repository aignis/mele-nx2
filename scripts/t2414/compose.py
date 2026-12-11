"""Compose two ordered F4 deltas over the immutable T2398 measured candidate."""
import sys,argparse,copy,json,hashlib,shlex,subprocess,datetime,shutil
from pathlib import Path
ROOT=Path('/mnt/v/masseffect/me1-sw2')
W=Path(__file__).resolve().parents[2]
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def check(p,h):assert sha(p)==h,(p,h)
def save(p,x):Path(p).write_text(json.dumps(x,indent=2)+'\n')
p=argparse.ArgumentParser();p.add_argument('--output',required=True);p.add_argument('--link',action='store_true');p.add_argument('--reuse-linked-elf',action='store_true');a=p.parse_args();out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
base=ROOT/'out/t2396-linux42'
assert sha(base/'thor.elf')=='c485b7c97a7a70122e12cb8da15340d356316fb9b1f44013969ea03c680b9095'
recipes=[ROOT/'out/t2407-worker-order/replacement-recipe.json',ROOT/'out/t2412-io-acquire/replacement-recipe.json']
for recipe,task in zip(recipes,['T2407','T2412']):
 assert sha(recipe)==read(W/('metadata/tasks/'+task+'/verification.json'))['replacement_recipe_sha256']
r=dict(rows=[row for recipe in recipes for row in read(recipe)['rows']],objects=2)
recipe=out/'replacement-recipe.json';save(recipe,r)
b=read(base/'identity.json');m=copy.deepcopy(b);r=read(recipe)
assert r['objects']==len(r['rows'])==2 and len({x['name'] for x in r['rows']})==2
objects={Path(path).name:dict(path=path,sha256=h) for path,h in b['selected']['thor'].items()}
changes={};evidence=[]
for row in r['rows']:
 old=objects[row['name']];prev=row['replaces']
 for item in (row,prev):
  for key in ('object','source','compile_receipt'):check(item[key],item[key+'_sha256'])
 assert old['sha256']==prev['object_sha256']==b['selected']['thor'][old['path']]
 check(old['path'],old['sha256']);assert row['object_sha256']!=old['sha256']
 changes[old['path']]=row['object'];del m['selected']['thor'][old['path']];m['selected']['thor'][row['object']]=row['object_sha256']
 evidence.append(dict(name=row['name'],previous=old['path'],previous_sha256=old['sha256'],new=row['object'],new_sha256=row['object_sha256']))
assert len(changes)==2
for path,h in b['selected']['thor'].items():check(path,h)
for path,h in m['selected']['thor'].items():check(path,h)
# Preserve argument order and every runtime/link option; redirect outputs only.
command=[]
for token in b['commands']['thor']:
 assert not token.startswith('@'),'Unexpected response file'
 command.append(changes.get(token,token.replace(str(base),str(out))))
m['commands']={'thor':command};m['selected']={'thor':m['selected']['thor']};m['frozen']={'thor':b['selected']['thor']}
m.update(task='T2414',status='LOCAL_ORDER_CANDIDATE_NOT_RUN',replacement_recipe_sha256=sha(recipe),replacements=evidence,launch_environment={'ME1_NATIVE_THREADS':'1'})
save(out/'identity.json',m);# recipe already written locally
(out/'run-link.sh').write_text('#!/bin/sh\nset -eu\ncd '+shlex.quote(str(out))+'\n'+shlex.join(command)+' > thor-link.log 2>&1\n')
# Explicit opt-in local launch contract: not executed by compose or run-link.
(out/'launch.sh').write_text('#!/bin/sh\nset -eu\nexport ME1_NATIVE_THREADS=1\nexec '+shlex.quote(str(out/'thor.elf'))+' "$@"\n')
if not a.link:print('PREPARED_NOT_RUN');raise SystemExit
if not a.reuse_linked_elf:subprocess.run(['sh',str(out/'run-link.sh')],check=True)
loads={line[5:].strip() for line in (out/'thor.map').read_text().splitlines() if line.startswith('LOAD ')}
assert set(m['selected']['thor'])<=loads
assert not set(changes)&loads
wanted=set(m['selected']['thor'])
for path in loads:
 name=Path(path).name
 if name.startswith('code_') or name in ('guest_modules_synth.o','dispatch_gen.o','thor-dispatch_gen.o'):assert path in wanted,path
unchanged={k:v for k,v in b['selected']['thor'].items() if k not in changes}
assert len(unchanged)==511 and len(wanted)==513
for path,h in unchanged.items():assert m['selected']['thor'][path]==h;check(path,h)
subprocess.run(['python3',str(W/'scripts/t2414/finalize.py'),str(out)],check=True)
manifest=read(out/'thor-manifest.json');manifest.update(task='T2414',status='LOCAL_ORDER_CANDIDATE_NOT_RUN',replacement_recipe_sha256=sha(recipe));save(out/'thor-manifest.json',manifest)
cfg=read(W/'metadata/tasks/T2330/verification.json')['configuration'];check(cfg['asset'],cfg['sha256']);assert Path(cfg['asset']).read_bytes()==b'0\n'
assert 'AArch64' in subprocess.check_output(['aarch64-linux-gnu-readelf','-h',str(out/'thor.elf')],text=True)
result=dict(task='T2414',status='IDENTITY_MAP_PASS_CANDIDATE_NOT_RUN',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_identity_sha256=sha(base/'identity.json'),replacement_recipe_sha256=sha(recipe),replaced=2,unchanged_corpus=464,dispatch=1,runtime=46,total_inputs=513,configuration=cfg,launch_environment=m['launch_environment'],replacements=evidence,conserved=unchanged,artifacts={n:dict(bytes=(out/n).stat().st_size,sha256=sha(out/n)) for n in ('thor.elf','thor.map','identity.json','run-link.sh','launch.sh','replacement-recipe.json','thor-manifest.json','probe-proof.json')},space_free={p:shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/']},limits=['Delta versus measured T2398: restore worker crossing at 15 PCs in code_369 and acquire reader at 0x6dc1e0 in code_139; no ring changes','Inherited runtime provenance gaps T2389 retained','No game execution, THOR-2 or SD'])
check(base/'thor.elf','c485b7c97a7a70122e12cb8da15340d356316fb9b1f44013969ea03c680b9095');result['measured_ELF_preserved_sha256']=sha(base/'thor.elf');save(out/'verification.json',result);print('PASS_T2414_2_REPLACED_464_DISPATCH_RUNTIME_RETAINED_NOT_RUN')
