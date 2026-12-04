"""Compose only T3015 calibration core into the retained T2766 diagnostic closure."""
from pathlib import Path
import subprocess,json,hashlib,sys,os,shlex,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3024';O.mkdir(exist_ok=True);T=Path('/tmp/me1-build/t3024');T.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)]
C=subprocess.check_output(G+['rev-parse','HEAD'],text=True).strip();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text())
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-3000:]);return p
S=O/'source';S.mkdir(exist_ok=True)
for n in ['lift_calibration.c','lift_calibration.h']:
 (S/n).write_bytes(subprocess.check_output(G+['show',C+':runtime/switch/source/'+n]))
sys.path.insert(0,str(W/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc';obj=T/'lift_calibration.o';dep=T/'lift_calibration.d'
cmd=[cc,'-std=gnu11','-O3','-g','-mcpu=cortex-a78c+crypto','-mtp=soft','-ftls-model=local-exec','-fPIE','-ffunction-sections','-fdata-sections','-fstack-usage','-MMD','-MF',str(dep),'-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-I'+str(S),'-c',str(S/'lift_calibration.c'),'-o',str(obj)]
rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(O/'lift_calibration.receipt.json'),command=cmd,source_repo=str(R),source_commit=C,sources=[('runtime/switch/source/lift_calibration.c',str(S/'lift_calibration.c'))],headers=[('runtime/switch/source/lift_calibration.h',str(S/'lift_calibration.h'))]);(O/'compile.log').write_text(out+err);assert rc==0,err
shutil.copy2(obj,O/obj.name);new=O/obj.name
base=read(R/'out/t2766/identity.json');selected=base['selected'].copy();old=next(p for p in selected if p.endswith('/lift_calibration.o'))
for p,h in selected.items():assert sha(p)==h,p
selected.pop(old);selected[str(new)]=sha(new)
cmd=[str(new) if x==old else x for x in base['command']];cmd[cmd.index('-o')+1]=str(O/'switch.elf');cmd=[('-Wl,-Map,'+str(O/'switch.map') if x.startswith('-Wl,-Map,') else x)for x in cmd]
os.environ.update(read(R/'out/t2438-f4-switch/link-command.json')['env'])
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n')
(O/'identity.json').write_text(json.dumps(dict(task='T3024',commit=C,base='out/t2766/identity.json',base_sha256=sha(R/'out/t2766/identity.json'),selected=selected,command=cmd,replacement={old:str(new)},coverage='PARTIAL_DIAGNOSTIC; inherited objects preserved by hash, source-object provenance incomplete'),indent=2)+'\n')
run(cmd,'link.log');print('LINK PASS',flush=True)
assert str(new) in (O/'switch.map').read_text()
run(['python3',W/'scripts/patch_replay_libgcc.py',O/'switch.elf',O/'switch-nx2.elf'],'patch.log')
run(['/opt/devkitpro/tools/bin/elf2nro',O/'switch-nx2.elf',O/'T3024-calibration.nro','--nacp='+str(R/'out/t2643/F4.nacp')],'elf2nro.log')
run(['python3',W/'scripts/check_nro.py',O/'T3024-calibration.nro',O/'switch-nx2.elf'],'check_nro.log')
(O/'verification.json').write_text(json.dumps(dict(task='T3024',status='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING',artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size)for p in [O/'switch.elf',O/'switch-nx2.elf',O/'switch.map',O/'T3024-calibration.nro']},selected_object_sha256=sha(new)),indent=2)+'\n');print('CHECK_NRO PASS',flush=True)
