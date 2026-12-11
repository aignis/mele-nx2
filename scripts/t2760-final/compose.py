from pathlib import Path
import subprocess,json,hashlib,shutil,shlex,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2760-final';O.mkdir(exist_ok=True);F=O/'inputs';F.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)];C=subprocess.check_output(G+['rev-parse','HEAD'],text=True).strip();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text());os.environ.update(read(R/'out/t2438-f4-switch/link-command.json')['env'])
def run(cmd,path):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);path.write_text(p.stdout+p.stderr);assert p.returncode==0,(path,p.stderr[-2000:]);return p
def finish(D,cmd,selected,name):
 D.mkdir(exist_ok=True);cmd=cmd.copy();cmd[cmd.index('-o')+1]=str(D/'switch.elf');cmd=[('-Wl,-Map,'+str(D/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
 for p,h in selected.items():assert sha(p)==h,p
 (D/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');(D/'identity.json').write_text(json.dumps(dict(task='T2745',commit=C,base='3b45eac5f4ad5e00436fb2296fb6a3b77791cdc2',selected=selected,command=cmd,coverage='PARTIAL_DIAGNOSTIC; inherited objects conserved by hash only; review/ISA pending'),indent=2))
 run(cmd,D/'link.log');print(name,'LINK PASS',flush=True)
 initial=read(D/'identity.json');(D/'identity.initial.json').write_text(json.dumps(initial,indent=2))
 loads=[l[5:].strip() for l in (D/'switch.map').read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'];initial['selected']={p:sha(p)for p in loads};initial['toolchain']={'path':cmd[0],'sha256':sha(cmd[0])};initial['producer_check']='See out/t2745/review.json; new object hashes must match producer receipts';(D/'identity.json').write_text(json.dumps(initial,indent=2))
 run(['python3',W/'scripts/patch_replay_libgcc.py',D/'switch.elf',D/'switch-nx2.elf'],D/'patch.log')
 nacp=R/'out/t2643/F4.nacp';run(['/opt/devkitpro/tools/bin/elf2nro',D/'switch-nx2.elf',D/(name+'.nro'),'--nacp='+str(nacp)],D/'elf2nro.log')
 run(['python3',W/'scripts/check_nro.py',D/(name+'.nro'),D/'switch-nx2.elf'],D/'check_nro.log')
 (D/'verification.json').write_text(json.dumps(dict(status='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING',artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size)for p in [D/'switch.elf',D/'switch-nx2.elf',D/(name+'.nro')]}),indent=2));print(name,'CHECK_NRO PASS',flush=True)

pin_overlay='ca60633d0f3b39a2c1f422d9708fa6ac465333f8';pin_collector='67d369b9';nm='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
a=json.loads(subprocess.check_output(G+['show',pin_overlay+':metadata/tasks/T2773/receipt.json']));b=json.loads(subprocess.check_output(G+['show',pin_collector+':metadata/tasks/T2764/receipt.json']));assert all(t['status']=='PASS'for t in b['tests']['tests'])
rows=[dict(a['object'],receipt='out/t2773/lift_overlay.receipt.json'),dict(next(x for x in b['objects']if x['path'].endswith('/r0v3_capture.o')),receipt='out/t2764/r0v3_capture.receipt.json')];frozen=[]
for row in rows:
 source=R/row['path'];rec=R/row['receipt'];assert sha(source)==row['sha256'] and sha(rec)==row['receipt_sha256'];symbols=subprocess.check_output([nm,str(source)],text=True);assert 'lift_calibration_'not in symbols
 if source.name=='r0v3_capture.o':assert ' T lift_r0v3_status_text'in symbols and ' T lift_r0v3_ack_status'in symbols
 dest=F/source.name;shutil.copy2(source,dest);shutil.copy2(rec,F/rec.name);frozen.append(dict(row,frozen=str(dest),symbols=symbols))
base=read(R/'out/t2643/identity.json');selected=base['selected']['switch'].copy();old=read(R/'out/t2760/identity.json');lib=R/'out/t2760/libvideocore-t2760.a';assert sha(lib)==read(R/'out/t2760/receipt.json')['archive']['sha256'];assert len(old['archive_members'])==187 and sum(not x['replaced']for x in old['archive_members'])==185
oldlib=next(p for p in selected if p.endswith('/libvideocore-f2.a'));overlay=next(p for p in selected if p.endswith('/lift_overlay.o'));replace={oldlib:str(lib),overlay:str(F/'lift_overlay.o')}
for p,h in selected.items():assert sha(p)==h
for p,n in replace.items():del selected[p];selected[n]=sha(n)
collector=F/'r0v3_capture.o';selected[str(collector)]=sha(collector);cmd=[replace.get(x,x)for x in base['commands']['switch']];cmd.insert(1,str(collector))
assert not any('calibration'in p for p in selected)
(O/'delta.json').write_text(json.dumps(dict(task='T2760',source_base='67b465ec',overlay_pin=pin_overlay,collector_pin=pin_collector,frozen=frozen,replacements=replace,collector_direct=str(collector),archive_sha256=sha(lib),archive_members=187,unchanged_members=185),indent=2))
finish(O,cmd,selected,'T2760-CP-visible')
symbols=subprocess.check_output([nm,str(O/'switch-nx2.elf')],text=True);assert 'lift_calibration_'not in symbols;assert ' T lift_r0v3_status_text'in symbols and ' T lift_r0v3_ack_status'in symbols
for row in frozen:assert sha(row['frozen'])==row['sha256']
(O/'isolation.json').write_text(json.dumps(dict(status='PASS',calibration_symbols=[],collector_defined=True,archive_sha256=sha(lib)),indent=2))
