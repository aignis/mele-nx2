"""Clean F4 relink with the receipted T2520 overlay, no 2.2 or SD access."""
from pathlib import Path
import subprocess,json,hashlib,shlex,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2533-fixed720';O.mkdir(exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
G=['git','--git-dir='+str(R/'.git')];F='506238816c9fae32768354fa0b1a5591f562cff0'
blob=lambda c,p:subprocess.check_output(G+['show',c+':'+p])
rec=json.loads((R/'out/t2520-fixed720/lift_overlay.o.receipt.json').read_text());obj=R/'out/t2520-fixed720/lift_overlay.o'
assert sha(obj)==rec['object']['sha256']=='2ebb3e2636e98363a30a2581936505ae5eee19ccea61a1ade125665933d659d3'
rows=[]
for x in rec['sources']+rec['headers']:
 if x.get('origin')!='git':continue
 p=x['git_path'];h=hashlib.sha256(blob(x['commit'],p)).hexdigest()
 assert h==x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
 assert sha(W/p)==h,p
 if p!='runtime/switch/source/lift_overlay.c':assert blob(F,p)==blob(x['commit'],p),p
 rows.append(dict(path=p,sha256=h))
base=R/'out/t2438-f4-switch';ident=json.loads((base/'identity.json').read_text());selected=dict(ident['selected']['switch']);command=[v for t in ident['commands']['switch'] for v in (shlex.split(Path(t[1:]).read_text()) if t.startswith('@') else [t])]
for p,h in selected.items():assert sha(p)==h,p
old=str(R/'out/t2309-f3/lift_overlay.o');assert old in selected
command=[str(obj) if x==old else x for x in command];del selected[old];selected[str(obj)]=sha(obj)
command[command.index('-o')+1]=str(O/'switch.elf');command=[('-Wl,-Map,'+str(O/'switch.map') if x.startswith('-Wl,-Map,') else x) for x in command]
assert {x for x in command if x.endswith(('.o','.a'))}==set(selected)
os.environ.update(json.loads((base/'link-command.json').read_text())['env'])
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(command)+'\n')
(O/'preflight.json').write_text(json.dumps(dict(status='PASS',base=F,verified=rows,selected=selected,delta='lift_overlay.o only; exact F4 renderer and layouts; no 2.2'),indent=2))
for cmd,name in [(command,'link.log'),(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(O/'switch.elf'),str(O/'switch-nx2.elf')],'patch.log'),(['/opt/devkitpro/tools/bin/elf2nro',str(O/'switch-nx2.elf'),str(O/'F4-fixed720-ME1.nro'),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log'),(['python3',str(W/'scripts/check_nro.py'),str(O/'F4-fixed720-ME1.nro'),str(O/'switch-nx2.elf')],'check_nro.log')]:
 with (O/name).open('w') as f:subprocess.run(cmd,check=True,cwd=O,stdout=f,stderr=subprocess.STDOUT)
for p,h in selected.items():assert sha(p)==h
isa=json.loads((W/'metadata/tasks/T2527/receipt.json').read_text())
for name in ['switch.elf','switch-nx2.elf','F4-fixed720-ME1.nro']:assert sha(O/name)==isa['candidate'][name],('ISA binding differs',name)
(O/'identity.json').write_text(json.dumps(dict(task='T2533',base=F,selected={'switch':selected},commands={'switch':command},artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in O.iterdir() if p.suffix in ['.elf','.nro','.map']},isa='T2527 reused: exact ELF and NRO bytes',coverage='Inherited objects conserved by hash, source-to-object not reaccredited; T2520 overlay compile receipt reused'),indent=2))
print('CLEAN_LINK_CHECK_NRO_EXACT_ISA_PASS')
