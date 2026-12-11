from pathlib import Path
import subprocess,json,hashlib,shutil,shlex,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2766';O.mkdir(exist_ok=True);F=O/'inputs';F.mkdir(exist_ok=True)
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

pin='388cf1b08e825c07774aac0740c6b9612b8f58f0';raw=subprocess.check_output(G+['show',pin+':metadata/tasks/T2763/receipt.json']);(O/'producer.pinned.json').write_bytes(raw);m=json.loads(raw);base=read(R/'out/t2745/calibration/identity.json');selected=base['selected'].copy();replacements={}
for row in m['objects']:
 name=Path(row['object']).name;source=R/row['object'];assert sha(source)==row['sha256'];rec=R/'out/t2763'/(name[:-2]+'.receipt.json');assert sha(rec)==row['receipt_sha256'];dest=F/name;shutil.copy2(source,dest);shutil.copy2(rec,F/rec.name);assert sha(dest)==row['sha256']
 old=next(p for p in selected if p.endswith('/'+name));replacements[old]=str(dest)
for old,new in replacements.items():del selected[old];selected[new]=sha(new)
cmd=[replacements.get(x,x)for x in base['command']]
assert selected[str(R/'out/t2734/lift_calibration.o')]=='ce35a7d9861604c3b1af6381900c212e8d673aa0943d90368625611ed4865924'
layout=R/'out/t2734/cal_layout.h';(O/'delta.json').write_text(json.dumps(dict(pin=pin,replacements=replacements,layout_sha256=sha(layout),retained_core_sha256=selected[str(R/'out/t2734/lift_calibration.o')]),indent=2))
finish(O,cmd,selected,'T2766-calibration-visible')
