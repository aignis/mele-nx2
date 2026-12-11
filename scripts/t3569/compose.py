"""Relink the diagnostic CP candidate with only E1's corrected selected overlay; no compilation/FTP."""
import argparse,copy,hashlib,json,os,shlex,shutil,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3569';O.mkdir(exist_ok=True)
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,d):Path(p).write_text(json.dumps(d,indent=2))
def run(cmd,log):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);Path(log).write_text(p.stdout+p.stderr);assert p.returncode==0,(str(log),p.stderr[-2000:]);return p.stdout
variants={'CP':('t3457','T3457-JOINT-ME1.nro')}
p=argparse.ArgumentParser();p.add_argument('--overlay-object',type=Path);p.add_argument('--overlay-receipt',type=Path);p.add_argument('--execute',action='store_true');a=p.parse_args()
plans=[]
for label,(task,nro) in variants.items():
 base=load(R/'out'/task/'link-selection.json');old=[x for x in base['selected']['switch']if Path(x).name=='lift_overlay.o'];assert len(old)==1
 plans.append(dict(label=label,base_selection=str(R/'out'/task/'link-selection.json'),base_selection_sha256=sha(R/'out'/task/'link-selection.json'),base_nro=str(R/'out'/task/nro),base_nro_sha256=sha(R/'out'/task/nro),old_overlay=old[0],old_overlay_sha256=base['selected']['switch'][old[0]],output_nro=str(O/label/('T3569-'+label+'-OVERLAY-FIX-ME1.nro'))))
save(O/'composition-plan.json',dict(task='T3569',status='WAITING_T3561_CP_OVERLAY' if not a.execute else 'COMPOSING',variants=plans,delta='Only capture-specific lift_overlay.o replaced; renderer and all other selected inputs unchanged',crash_diagnosis='T3562 mutex arbitration abort; clock fix is not a demonstrated crash fix',physical_testing='Separate diagnostic candidate; no physical request or FTP in this task',FTP=False))
if not a.execute:print('PREPARED isolated CP selection; waiting T3561 overlay');raise SystemExit(0)
assert a.overlay_object and a.overlay_receipt
rec=load(a.overlay_receipt);assert rec['compile_returncode']==0 and sha(a.overlay_object)==rec['object']['sha256']
rr=copy.deepcopy(rec);digest=rr.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(rr,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
for s in rec['sources']+rec['headers']:assert s['sha256_before']==s['sha256_after']
# Require the capture-specific repair and verify its frozen Git inputs.
assert sha(a.overlay_object)=='55093066fade12eb4af3d3ba1526330868a0671138ff0c17a97ba1c2c9056c2a'
assert sha(a.overlay_receipt)=='700e51aba60ba4a76ee986d3613f137e4441e7ba96a28b799ee80f941942ce28'
assert plans[0]['base_nro_sha256']=='24da1132807b6817baf1dc65cb46b7cacdb7f7735294e2729ee1d616697ad809'
verification=[]
for x in rec['sources']+rec['headers']:
 blob=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',x['commit']+':'+x['git_path']])
 h=hashlib.sha256(blob).hexdigest();assert h==x['sha256_before']==x['git_blob_sha256']
 verification.append(dict(path=x['git_path'],commit=x['commit'],sha256=h))
oldrec=load(R/'out/t3452/consumers/lift_overlay.o.receipt.json')
assert sorted(x['sha256_before']for x in oldrec['headers'])==sorted(x['sha256_before']for x in rec['headers'])
def source_blob(x):
 return subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',x['commit']+':'+x['git_path']]).decode()
oldsrc=source_blob(oldrec['sources'][0]);newsrc=source_blob(rec['sources'][0])
start='static uint64_t runtime_now(void)';end='void lift_overlay_runtime_init(void)'
assert oldsrc.split(start)[0]==newsrc.split(start)[0]
assert oldsrc.split(end)[1:]==newsrc.split(end)[1:]
assert oldsrc.count(start)==newsrc.count(start)==1
oldobj=plans[0]['old_overlay']
def abi(obj):
 return sorted(' '.join(l.split()[1:]) for l in subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-g',obj],text=True).splitlines() if len(l.split())==3)
assert abi(oldobj)==abi(a.overlay_object)
performance={str(p):sha(p)for p in (R/'out/t3557').glob('*/*.nro')};assert len(performance)==3
save(O/'source-abi-verification.json',dict(git_inputs=verification,headers_identical=True,global_symbols_identical=True,performance_before=performance))
assert shutil.disk_usage('/mnt/c').free>40*1024**3 and shutil.disk_usage('/mnt/v').free>40*1024**3
os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);deliveries=[]
for plan in plans:
 label=plan['label'];D=O/label;B=Path('/mnt/v/masseffect/build/t3569')/label;D.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
 assert not (D/'link.log').exists() and not (B/'switch.elf').exists(),'No overwrite of completed/running evidence'
 base=load(plan['base_selection']);d=copy.deepcopy(base);old=plan['old_overlay'];replacement=str(a.overlay_object)
 for path,h in base['selected']['switch'].items():assert sha(path)==h,path
 del d['selected']['switch'][old];d['selected']['switch'][replacement]=sha(a.overlay_object)
 assert {k:v for k,v in base['selected']['switch'].items()if k!=old}=={k:v for k,v in d['selected']['switch'].items()if k!=replacement}
 cmd=[replacement if x==old else x for x in base['commands']['switch']];assert cmd.count(replacement)==1;cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
 d.update(task='T3569',variant=label,base_selection_sha256=plan['base_selection_sha256'],commands={'switch':cmd},overlay_repair=dict(object=str(a.overlay_object),sha256=sha(a.overlay_object),receipt=str(a.overlay_receipt),receipt_sha256=sha(a.overlay_receipt)),source_commit=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','integration/me1'],text=True).strip());d['objects']=[x for x in d['objects']if x.get('member')!='lift_overlay.o']+[dict(member='lift_overlay.o',path=replacement,sha256=sha(a.overlay_object),receipt=str(a.overlay_receipt),receipt_sha256=sha(a.overlay_receipt))]
 save(D/'link-selection.json',d);(D/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');run(['sh',D/'run-link.sh'],D/'link.log')
 loads={l[5:].strip()for l in (B/'switch.map').read_text().splitlines()if l.startswith('LOAD ')};assert set(d['selected']['switch'])<=loads
 run(['python3',W/'scripts/patch_replay_libgcc.py',B/'switch.elf',B/'switch-nx2.elf'],D/'patch.log');shutil.copyfile(R/'out/t2643/F4.nacp',D/'F4.nacp');nro=Path(plan['output_nro']);run(['/opt/devkitpro/tools/bin/elf2nro',B/'switch-nx2.elf',nro,'--nacp='+str(D/'F4.nacp')],D/'elf2nro.log');run(['python3',W/'scripts/check_nro.py',nro,B/'switch-nx2.elf'],D/'check_nro.log')
 for name in ['switch.elf','switch-nx2.elf','switch.map']:shutil.copyfile(B/name,D/name)
 row=dict(task='T3569',variant=label,status='PASS_LINK_AND_CHECK_NRO_STRUCTURE',nro=str(nro),bytes=nro.stat().st_size,sha256=sha(nro),selection_sha256=sha(D/'link-selection.json'),changed_selected_inputs=['lift_overlay.o'],renderer_unchanged=True,CP_guards_unchanged=True,review='PENDING',ISA='PENDING',FTP=False,configuration='Separate CP diagnostic; retain T3457 capture configuration and automatic closure',autonomous='Retain T3457 diagnostic phases/progress/persistence/automatic exit; only runtime_now corrected',crash_cause='T3562 mutex arbitration abort is not fixed by overlay clock correction',risk='F1 ASC risk #882 remains unresolved'if label=='F1'else None,provenance='New overlay receipt; inherited inputs conserved by hash, no global provenance PASS')
 save(D/'delivery.json',row);deliveries.append(row);save(O/'delivery.json',dict(task='T3569',variants=deliveries,review='PENDING',ISA='PENDING',crash_diagnosis='T3562: mutex arbitration abort; this composition is not its repair',FTP=False));print('LINKED FOR REVIEW/ISA',label,sha(nro),flush=True)

assert all(sha(p)==h for p,h in performance.items())
save(O/'performance-preserved.json',dict(unchanged=True,files=performance))
inputs=[]
for p in sorted(O.rglob('*')):
 if p.is_file():inputs.append(dict(path=str(p),sha256=sha(p),bytes=p.stat().st_size))
inputs += [dict(path=str(a.overlay_object),sha256=sha(a.overlay_object)),dict(path=str(a.overlay_receipt),sha256=sha(a.overlay_receipt))]
save(O/'review-isa-inputs.json',dict(task='T3569',base_nro=plans[0]['base_nro'],base_sha256=plans[0]['base_nro_sha256'],delta='Only capture-specific lift_overlay.o replaced; ABI unchanged; no performance overlay',files=inputs,review='PENDING',ISA='PENDING',delivery_enabled=False,FTP=False))
