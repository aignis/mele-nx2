"""Prepare clean 2.2 link commands only; never build, execute banks, Thor or FTP.
WSL: python3 prepare.py ROOT OUT [--replacement-recipe committed-E1.json]
Primary binary base is F4; 5.1 is recorded separately and never implicitly selected.
"""
from pathlib import Path
import argparse,hashlib,json,shlex,subprocess,re
p=argparse.ArgumentParser();p.add_argument('root');p.add_argument('out');p.add_argument('--replacement-recipe');a=p.parse_args()
W=Path(a.root).resolve();R=Path('/mnt/v/masseffect/me1-sw2');O=Path(a.out);O.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
def read(p):return json.loads(Path(p).read_text(encoding='utf-8-sig'))
def path(p):
 p=p.replace('\\','/');return Path('/mnt/'+p[0].lower()+p[2:]) if re.match(r'^[A-Za-z]:',p) else Path(p)
def sha(p):
 h=hashlib.sha256()
 with path(str(p)).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
checks=[]
def check(p,h):
 assert sha(p)==h,str(p);checks.append({'path':str(p),'sha256':h})
imports={'135a7f99':['metadata/tasks/T2483/diagnosis.json','scripts/t2483/collect.py'],'54c5b166':['metadata/tasks/T2491/receipt.json','scripts/t2491/verify.py'],'c59afac1':['metadata/tasks/T2486/evidence.json','metadata/tasks/T2486/wait-bank.json'],'594fe638':['scripts/t2486/run_bank.py']}
for commit,files in imports.items():
 for f in files:
  blob=subprocess.check_output(G+['show',commit+':'+f]);actual=(W/f).read_bytes();assert actual.replace(b'\r\n',b'\n')==blob.replace(b'\r\n',b'\n'),f
v=read(W/'metadata/tasks/T2491/receipt.json');check(v['manifest'],v['manifest_sha256']);m=read(path(v['manifest']))
for f in m['files']:
 assert path(f['local']).stat().st_size==f['bytes'];check(f['local'],f['sha256'])
check(v['archive']['local_zip'],v['archive']['sha256'])
d=read(W/'metadata/tasks/T2483/diagnosis.json');check(d['photo']['source'],d['photo']['sha256']);check(d['photo']['archive'],d['photo']['archive_sha256'])
for f,h in d['physical_hashes'].items():check(f,h)
b=read(W/'metadata/tasks/T2486/evidence.json')
for f,info in b['files'].items():
 fp=R/b['canonical']/f;assert fp.stat().st_size==info['bytes'];check(fp,info['sha256'])
reference={'switch':R/'out/t2438-f4-switch','thor':R/'out/t2438-f4-thor'}
check(reference['switch']/'F4-ME1.nro',v['nro_sha256'])
base='caccffbe68a4249a0aebb2086961e86dd377da50'
recipe=read(a.replacement_recipe) if a.replacement_recipe else None
if recipe:
 assert recipe['task']=='T2486' and recipe['base_source_commit']==base and recipe['binary_base']=='F4'
 assert recipe['rows'] and recipe['commit'] and recipe['evidence']
 subprocess.run(G+['merge-base','--is-ancestor',base,recipe['commit']],check=True)
 changes=subprocess.check_output(G+['diff','--name-only',base,recipe['commit']],text=True).splitlines()
 production=[f for f in changes if f.startswith(('renderer/','runtime/'))]
 assert production and set(production)==set(recipe['production_paths'])
 assert all(f.startswith('renderer/') or f in ['runtime/switch/source/lift_videocore_bridge.c','runtime/switch/source/lift_videocore_bridge.h','runtime/switch/source/lift_videocore_abi.h'] for f in production),'Only E1 2.2 production delta allowed; no 5.1/thread changes'
selected_changes={};semaphore_delta={}
for target,ref in reference.items():
 ident=read(ref/'identity.json');selected=ident['selected'][target].copy();command=[v for t in ident['commands'][target] for v in (shlex.split(Path(t[1:]).read_text()) if t.startswith('@') else [t])]
 # Frozen F4 inventory must remain byte-identical; no inherited-object provenance upgrade.
 for f,h in selected.items():check(f,h)
 separate=read(R/'out/t2478-semaphore-substep'/target/'identity.json')
 delta=[{'name':Path(f).name,'old':f,'old_sha256':h,'new':separate['new'],'new_sha256':sha(separate['new'])} for f,h in selected.items() if f==separate['replaced']]
 assert len(delta)==1;semaphore_delta[target]=delta
 replacements={};rows=[]
 for row in (recipe['rows'] if recipe else []):
  if row['target']!=target:continue
  matches=[f for f in selected if Path(f).name==row['name']];assert len(matches)==1
  old=matches[0];assert row['replaces_sha256']==selected[old]
  for key in ['object','compile_receipt']:check(row[key],row[key+'_sha256'])
  assert Path(old).name!='lift_threads.o' and row['object']!=old
  replacements[old]=row['object'];del selected[old];selected[row['object']]=row['object_sha256'];rows.append(row)
 if recipe:assert rows,'Both target object sets/evidence are required before link preparation'
 selected_changes[target]=rows
 out=O/target;out.mkdir(exist_ok=True)
 command=[replacements.get(t,t) for t in command];command[command.index('-o')+1]=str(out/(target+'.elf'));command=[('-Wl,-Map,'+str(out/(target+'.map')) if t.startswith('-Wl,-Map,') else t) for t in command]
 assert {x for x in command if x.endswith(('.o','.a'))}==set(selected)
 save(out/'identity.json',{'task':'T2494','binary_base':'F4','source_base':base,'selected':{target:selected},'commands':{target:command},'delta_22':rows,'delta_51_selected':False,'base_identity_sha256':sha(ref/'identity.json')})
 (out/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+('echo "BLOCKED: committed E1 2.2 objects/receipts not received" >&2\nexit 1\n' if not recipe else '')+'test ! -e '+shlex.quote(str(out/(target+'.elf')))+'\ncd '+shlex.quote(str(out))+'\n'+shlex.join(command)+' > link.log 2>&1\n')
receipt={'task':'T2494','status':'PREPARED_NOT_LINKED','base_source_commit':base,'integration_preparation_base':'97241d312e4a88e1fb3894b32856280e29088aac','imports':imports,'physical_reference':{'F4_NRO_SHA256':v['nro_sha256'],'build':v['build'],'run':v['run'],'termination_established':False},'delta_vs_F4':{'22':selected_changes,'51_separate_not_selected':semaphore_delta,'other_binary_changes':[]},'verification':checks,'banks_repeated':False,'analysis_repeated':False,'nro_created':False,'link_executed':False,'pending':['Committed E1/T2486 exclusive production delta + Switch/Thor objects and compile receipts','Validate source-to-object receipt closure before actual link, single review, QEMU/check_nro/ISA','THOR-2 then physical Switch comparison; no gain accepted yet'],'limits':['Frozen F4 inherited objects preserved by hash only; no global provenance PASS','T2483 cause unresolved; T2491 process termination unestablished','5.1 T2478 substep retained independently; T2477 later substep not implicitly included']}
save(O/'preparation.json',receipt);print('PASS evidence hashes; F4 inventories preserved; 2.2 links blocked pending E1; 5.1 separate')
