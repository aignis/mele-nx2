from pathlib import Path
import subprocess,json,hashlib,shlex,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2520-fixed720';B=Path('/tmp/me1-build/t2520');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
os.environ.update(GIT_DIR=str(R/'.git/worktrees/me1-sw2-da9869'),GIT_WORK_TREE=str(W))
commit=subprocess.check_output(['git','-C',str(W),'rev-parse','HEAD'],text=True).strip()
rec=json.loads((R/'out/t2309-f3/lift_overlay.o.receipt.json').read_text());cmd=rec['command'];source=W/'runtime/switch/source/lift_overlay.c';obj=B/'lift_overlay.o';dep=B/'lift_overlay.d'
cmd=[x.replace('/mnt/v/masseffect/me1-sw2/out/t2309-f3/source',str(W)) for x in cmd]
cmd[cmd.index('-MF')+1]=str(dep);cmd[cmd.index('-o')+1]=str(obj)
wrap=['python3',str(W/'scripts/t1987/compile_with_receipt.py'),'--source-repo',str(W),'--source-commit',commit,'--source','runtime/switch/source/lift_overlay.c='+str(source),'--object',str(obj),'--output-receipt',str(O/'lift_overlay.o.receipt.json'),'--depfile',str(dep),'--depfile-repo-root',str(W),'--']+cmd
subprocess.run(wrap,check=True,cwd=B)
import shutil
shutil.copyfile(obj,O/obj.name)
base=R/'out/t2438-f4-switch';ident=json.loads((base/'identity.json').read_text());selected=ident['selected']['switch'];command=[v for t in ident['commands']['switch'] for v in (shlex.split(Path(t[1:]).read_text()) if t.startswith('@') else [t])]
for p,h in selected.items():assert sha(p)==h,p
old=str(R/'out/t2309-f3/lift_overlay.o');assert old in selected
command=[str(O/obj.name) if x==old else x for x in command];del selected[old];selected[str(O/obj.name)]=sha(obj)
command[command.index('-o')+1]=str(O/'switch.elf');command=[('-Wl,-Map,'+str(O/'switch.map') if x.startswith('-Wl,-Map,') else x) for x in command]
assert {x for x in command if x.endswith(('.o','.a'))}==set(selected)
os.environ.update(json.loads((base/'link-command.json').read_text())['env'])
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(command)+'\n')
for cmd,name in [(command,'link.log'),(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(O/'switch.elf'),str(O/'switch-nx2.elf')],'patch.log'),(['/opt/devkitpro/tools/bin/elf2nro',str(O/'switch-nx2.elf'),str(O/'F4-fixed720-ME1.nro'),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log'),(['python3',str(W/'scripts/check_nro.py'),str(O/'F4-fixed720-ME1.nro'),str(O/'switch-nx2.elf')],'check_nro.log')]:
 with (O/name).open('w') as f:subprocess.run(cmd,check=True,cwd=B,stdout=f,stderr=subprocess.STDOUT)
for p,h in selected.items():assert sha(p)==h
(O/'identity.json').write_text(json.dumps(dict(task='T2520',commit=commit,base='506238816c9fae32768354fa0b1a5591f562cff0',selected={'switch':selected},commands={'switch':command},delta='lift_overlay.o only; renderer archive unchanged F4; no 2.2',artifacts={p.name:sha(p) for p in O.iterdir() if p.suffix in ['.elf','.nro','.map','.o']},gates='LINK_CHECK_NRO_PASS; QEMU/review/ISA pending'),indent=2)+'\n')
print('LINK_CHECK_NRO_PASS')
