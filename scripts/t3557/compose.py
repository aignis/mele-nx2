"""Relink three independent controls with only E1's corrected selected overlay; no compilation/FTP."""
import argparse,copy,hashlib,json,os,shlex,shutil,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');W=Path(__file__).resolve().parents[2];O=R/'out/t3557';O.mkdir(exist_ok=True)
def sha(p):return hashlib.file_digest(Path(p).open('rb'),'sha256').hexdigest()
def load(p):return json.loads(Path(p).read_text())
def save(p,d):Path(p).write_text(json.dumps(d,indent=2))
def run(cmd,log):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);Path(log).write_text(p.stdout+p.stderr);assert p.returncode==0,(str(log),p.stderr[-2000:]);return p.stdout
variants={'F4':('t3264','T3264-OFF-ME1.nro'),'BLACKBOX':('t3490','T3490-BLACKBOX-AUTO-ME1.nro'),'F1':('t3540','T3540-F1-EXPERIMENTAL-ME1.nro')}
p=argparse.ArgumentParser();p.add_argument('--overlay-object',type=Path);p.add_argument('--overlay-receipt',type=Path);p.add_argument('--execute',action='store_true');a=p.parse_args()
plans=[]
for label,(task,nro) in variants.items():
 base=load(R/'out'/task/'link-selection.json');old=[x for x in base['selected']['switch']if Path(x).name=='lift_overlay.o'];assert len(old)==1
 plans.append(dict(label=label,base_selection=str(R/'out'/task/'link-selection.json'),base_selection_sha256=sha(R/'out'/task/'link-selection.json'),base_nro=str(R/'out'/task/nro),base_nro_sha256=sha(R/'out'/task/nro),old_overlay=old[0],old_overlay_sha256=base['selected']['switch'][old[0]],output_nro=str(O/label/('T3557-'+label+'-OVERLAY-FIX-ME1.nro'))))
save(O/'composition-plan.json',dict(task='T3557',status='WAITING_T3556_OVERLAY' if not a.execute else 'COMPOSING',variants=plans,delta='Only lift_overlay.o per variant; renderers/CP guards/runtime unchanged',crash_diagnosis='WAITING_E4_VERIFIED_ORIGINALS; clock fix alone is not a demonstrated crash fix',physical_testing='No new physical request before crash diagnosis or explicit decision',FTP=False))
if not a.execute:print('PREPARED three isolated selections; waiting E1 overlay');raise SystemExit(0)
assert a.overlay_object and a.overlay_receipt
rec=load(a.overlay_receipt);assert rec['compile_returncode']==0 and sha(a.overlay_object)==rec['object']['sha256']
rr=copy.deepcopy(rec);digest=rr.pop('receipt_digest_sha256');assert hashlib.sha256(json.dumps(rr,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()==digest
for s in rec['sources']+rec['headers']:assert s['sha256_before']==s['sha256_after']
# Accept only E1's exact selected-overlay repair, not the current integration overlay.
assert any(s['sha256_before']=='450bef725cccf37c48a406735e92dcc5e2adc0b092e57e4ecc33396b9d346f22'for s in rec['sources']), 'Wrong overlay source; require T3554 selected_overlay.c identity'
assert sha(R/'out/t3554/selected_overlay.c')=='450bef725cccf37c48a406735e92dcc5e2adc0b092e57e4ecc33396b9d346f22'
assert shutil.disk_usage('/mnt/c').free>40*1024**3 and shutil.disk_usage('/mnt/v').free>40*1024**3
os.environ.update(load(R/'out/t2438-f4-switch/link-command.json')['env']);deliveries=[]
for plan in plans:
 label=plan['label'];D=O/label;B=Path('/mnt/v/masseffect/build/t3557')/label;D.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
 assert not (D/'link.log').exists() and not (B/'switch.elf').exists(),'No overwrite of completed/running evidence'
 base=load(plan['base_selection']);d=copy.deepcopy(base);old=plan['old_overlay'];replacement=str(a.overlay_object)
 for path,h in base['selected']['switch'].items():assert sha(path)==h,path
 del d['selected']['switch'][old];d['selected']['switch'][replacement]=sha(a.overlay_object)
 assert {k:v for k,v in base['selected']['switch'].items()if k!=old}=={k:v for k,v in d['selected']['switch'].items()if k!=replacement}
 cmd=[replacement if x==old else x for x in base['commands']['switch']];assert cmd.count(replacement)==1;cmd[cmd.index('-o')+1]=str(B/'switch.elf');cmd=[('-Wl,-Map,'+str(B/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
 d.update(task='T3557',variant=label,base_selection_sha256=plan['base_selection_sha256'],commands={'switch':cmd},overlay_repair=dict(object=str(a.overlay_object),sha256=sha(a.overlay_object),receipt=str(a.overlay_receipt),receipt_sha256=sha(a.overlay_receipt)),source_commit=subprocess.check_output(['git','--git-dir='+str(R/'.git'),'rev-parse','integration/me1'],text=True).strip());d['objects']=[x for x in d['objects']if x.get('member')!='lift_overlay.o']+[dict(member='lift_overlay.o',path=replacement,sha256=sha(a.overlay_object),receipt=str(a.overlay_receipt),receipt_sha256=sha(a.overlay_receipt))]
 save(D/'link-selection.json',d);(D/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');run(['sh',D/'run-link.sh'],D/'link.log')
 loads={l[5:].strip()for l in (B/'switch.map').read_text().splitlines()if l.startswith('LOAD ')};assert set(d['selected']['switch'])<=loads
 run(['python3',W/'scripts/patch_replay_libgcc.py',B/'switch.elf',B/'switch-nx2.elf'],D/'patch.log');shutil.copyfile(R/'out/t2643/F4.nacp',D/'F4.nacp');nro=Path(plan['output_nro']);run(['/opt/devkitpro/tools/bin/elf2nro',B/'switch-nx2.elf',nro,'--nacp='+str(D/'F4.nacp')],D/'elf2nro.log');run(['python3',W/'scripts/check_nro.py',nro,B/'switch-nx2.elf'],D/'check_nro.log')
 for name in ['switch.elf','switch-nx2.elf','switch.map']:shutil.copyfile(B/name,D/name)
 row=dict(task='T3557',variant=label,status='PASS_LINK_AND_CHECK_NRO_STRUCTURE',nro=str(nro),bytes=nro.stat().st_size,sha256=sha(nro),selection_sha256=sha(D/'link-selection.json'),changed_selected_inputs=['lift_overlay.o'],renderer_unchanged=True,CP_guards_unchanged=True,review='PENDING',ISA='PENDING',FTP=False,configuration='Diagnosis OFF; /switch/me1-r0v3.cfg absent',autonomous='Retained 100 s/progress/persistence/exit; overlay clock corrected only',crash_cause='NOT_YET_LOCATED_WAITING_E4',risk='F1 ASC risk #882 remains unresolved'if label=='F1'else None,provenance='New overlay receipt; inherited inputs conserved by hash, no global provenance PASS')
 save(D/'delivery.json',row);deliveries.append(row);save(O/'delivery.json',dict(task='T3557',variants=deliveries,review='PENDING',ISA='PENDING',crash_diagnosis='WAITING_E4_VERIFIED_ORIGINALS',FTP=False));print('LINKED FOR REVIEW/ISA',label,sha(nro),flush=True)
