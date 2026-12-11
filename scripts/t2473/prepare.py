"""Prepare F5/5.1 substep over F4; never launch Thor, build NRO or run E1 tests.
Run in WSL. --replacement-recipe consumes T2472-only rows with target thor/switch,
name, object, object_sha256, source, source_sha256, compile_receipt,
compile_receipt_sha256, and replaces.object_sha256. Requires E1 committed evidence.
"""
from pathlib import Path
import argparse,hashlib,json,shlex,shutil,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2]
def read(p):return json.loads(Path(p).read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
p=argparse.ArgumentParser();p.add_argument('--replacement-recipe',type=Path);p.add_argument('--link',action='store_true');a=p.parse_args()
O=R/'out/t2473-f5-preparation';O.mkdir(exist_ok=True)
assert not a.link or a.replacement_recipe,'E1 objects/evidence required before link'
receipt=dict(task='T2473',base_commit='fef2a29a778e358f8a01fe7daf6daa0bc2d28337',status='PREPARED_WAITING_T2472',production_owner='T2472',full_F5=False,tests_repeated=False,thor_executed=False,nro_created=False)
receipt['reference']={}
for name,h in [('t2438-f4-thor/thor.elf','260954b74f439c667b74bc3c4f3096e529dc84b757eb9f88bd569985c57a0cf2'),('t2438-f4-switch/F4-ME1.nro','054db359aed37359cefea2b68b6942e8b6fdcee2a7c33b82835f1afbb5d640f3')]:
 assert sha(R/'out'/name)==h;receipt['reference'][name]=h
recipe=read(a.replacement_recipe) if a.replacement_recipe else None
if recipe:
 assert recipe['task']=='T2472' and recipe['commit'] and recipe['evidence']
 assert subprocess.check_output(['git','merge-base','--is-ancestor',recipe['commit'],'HEAD'])==b''
 assert recipe['rows']
 receipt['E1_recipe']=dict(path=str(a.replacement_recipe),sha256=sha(a.replacement_recipe),commit=recipe['commit'],evidence=recipe['evidence'])
for target,base in [('thor',R/'out/t2438-f4-thor'),('switch',R/'out/t2438-f4-switch')]:
 b=read(base/'identity.json');selected=b['selected'][target].copy();command=b['commands'][target].copy();out=O/target;out.mkdir(exist_ok=True)
 # Expand the frozen response file before rewriting any path.
 command=[v for t in command for v in (shlex.split(Path(t[1:]).read_text()) if t.startswith('@') else [t])]
 for path,h in selected.items():assert sha(path)==h,path
 changes={}
 for row in (recipe['rows'] if recipe else []):
  if row['target']!=target:continue
  matches=[path for path in selected if Path(path).name==row['name']];assert len(matches)==1
  old=matches[0];assert selected[old]==row['replaces']['object_sha256']
  for key in ('object','source','compile_receipt'):assert sha(row[key])==row[key+'_sha256']
  assert old!=row['object'];changes[old]=row['object'];del selected[old];selected[row['object']]=row['object_sha256']
 command=[changes.get(t,t) for t in command]
 command[command.index('-o')+1]=str(out/(target+'.elf'))
 command=[('-Wl,-Map,'+str(out/(target+'.map')) if t.startswith('-Wl,-Map,') else t) for t in command]
 if recipe:
  assert changes,'Missing target replacements'
  assert {t for t in command if t.endswith(('.o','.a'))}==set(selected)
 save(out/'identity.json',dict(task='T2473',selected={target:selected},commands={target:command},replacements=changes,base_identity_sha256=sha(base/'identity.json'),status='PREPARED_NOT_LINKED'))
 (out/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+('echo "T2472 inputs not received" >&2\nexit 1\n' if not recipe else '')+'cd '+shlex.quote(str(out))+'\n'+shlex.join(command)+' > link.log 2>&1\n')
 if a.link:
  assert min(shutil.disk_usage(x).free for x in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
  assert not (out/(target+'.elf')).exists(),'Clean link output required'
  subprocess.run(['sh',str(out/'run-link.sh')],check=True)
  loads={l[5:].strip() for l in (out/(target+'.map')).read_text().splitlines() if l.startswith('LOAD ')}
  assert set(selected)<=loads and not set(changes)&loads
  for path,h in selected.items():assert sha(path)==h
  receipt[target]=dict(elf_sha256=sha(out/(target+'.elf')),map_sha256=sha(out/(target+'.map')))
prep=read(R/'out/t2438-thor2/preparation.json');receipt['protocol']=prep['protocol'];receipt['protocol']['run_commands']=[]
receipt['protocol']['analysis_command']='PENDING freshly bound F4/substep pair'
receipt['save_inventory_sha256']=sha(R/'out/t2438-thor2/candidate/save-inventory.json')
receipt['harness_templates']={}
H=O/'thor2-templates';H.mkdir(exist_ok=True)
for src in (R/'out/t2438-thor2/candidate').iterdir():
 if src.suffix=='.py' or src.name in ['save-inventory.json','heap-test.json','task-test.json','symbols.json','thor-manifest.json']:
  dst=H/(src.name+'.template');shutil.copyfile(src,dst);receipt['harness_templates'][src.name]=sha(dst)
receipt['pending']=['T2472 committed objects/receipts and existing tests evidence; do not repeat tests','Fresh ELF symbol/probe rebinding for both F4 control and candidate before runnable launchers','Thor released by E1; identical save, transform, cfg0 and environment; 30s + 3x60s; counters/frame, thread CPU/frame, dispersion and F0/previous deltas','QEMU/check_nro/single review/ISA on exact candidate before any upload','5.1 remaining mutex/condition/semaphore coverage requires E1 inventory; first substep does not close 5.1','5.2 waits and 5.3 priority remain pending; no full F5 label']
if a.link:receipt['status']='LINKED_SUBSTEP_ONLY_NOT_VALIDATED'
save(O/'preparation.json',receipt)
print(receipt['status'])
