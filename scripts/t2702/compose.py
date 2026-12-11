from pathlib import Path
import subprocess,sys,json,tarfile,io,hashlib,shutil,shlex,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2702';O.mkdir(exist_ok=True);S=O/'source';S.mkdir(exist_ok=True);C='a4f59b24f284e0a3c741859acc5430d184a28b86';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text())
G=['git','-C',str(R)]
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'runtime','scripts/t1987'])))as t:t.extractall(S,filter='data')
sys.path.insert(0,str(S/'scripts/t1987'));from compile_with_receipt import compile_with_receipt
T=Path('/tmp/me1-build/t2702');T.mkdir(parents=True,exist_ok=True);obj=T/'lift_overlay.o';dep=T/'lift_overlay.o.d';gp='runtime/switch/source/lift_overlay.c'
cmd=read(R/'out/t2309-f3/lift_overlay.o.receipt.json')['command'];cmd=[x.replace(str(R/'out/t2309-f3/source'),str(S))for x in cmd if not x.startswith('-I/tmp/') and x!='-Ibuild-133-savedata-names-ME1'];cmd[cmd.index('-o')+1]=str(obj);cmd[cmd.index('-MF')+1]=str(dep)
probe=cmd.copy();probe[probe.index('-c')]='-M';probe[probe.index('-o')+1]=str(T/'deps');subprocess.run(probe,check=True,capture_output=True)
paths=dep.read_text().replace('\\\n',' ').split(':',1)[1].split();headers=[(Path(p).relative_to(S).as_posix(),p)for p in paths if Path(p).is_file() and Path(p).is_relative_to(S) and Path(p)!=S/gp]
rec,rc,out,err=compile_with_receipt(object_path=str(obj),receipt_path=str(O/'lift_overlay.o.receipt.json'),command=cmd,source_repo=str(R),source_commit=C,sources=[(gp,str(S/gp))],headers=headers,depfile=str(dep),depfile_repo_root=str(S));(O/'compile.log').write_text(out+err);assert rc==0,err;shutil.copy2(obj,O/'lift_overlay.o');print('COMPILE PASS',flush=True)
b=read(R/'out/t2643/identity.json');selected=b['selected']['switch'].copy();old_overlay=next(p for p in selected if p.endswith('/lift_overlay.o'));old_lib=next(p for p in selected if p.endswith('/libvideocore-f2.a'));replacements={old_overlay:str(O/'lift_overlay.o'),old_lib:str(R/'out/t2698/libvideocore-full-t2698.a')}
for p,h in selected.items():assert sha(p)==h,p
for p,n in replacements.items():del selected[p];selected[n]=sha(n)
assert selected[replacements[old_lib]]=='2cc7d58e4db2c0a40308bd6000e9a7c9421d9171cea585bd7a760754193ed178'
for x in read(R/'out/t2698/delivery.json')['receipts']:assert sha(R/x['path'])==x['sha256']
cmd=[replacements.get(x,x)for x in b['commands']['switch']];cmd[cmd.index('-o')+1]=str(O/'switch.elf');cmd=[('-Wl,-Map,'+str(O/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
(O/'identity.json').write_text(json.dumps(dict(task='T2702',commit=C,base='out/t2643',selected={'switch':selected},commands={'switch':cmd},replacements=replacements,provenance='New overlay receipt; T2698 eleven-object receipts reused; retained sources partial'),indent=2)+'\n');(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');os.environ.update(read(R/'out/t2438-f4-switch/link-command.json')['env'])
def run(cmd,name):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);(O/name).write_text(p.stdout+p.stderr);assert p.returncode==0,(name,p.stderr[-2500:])
run(cmd,'link.log');print('LINK PASS',flush=True)
run(['python3',W/'scripts/patch_replay_libgcc.py',O/'switch.elf',O/'switch-nx2.elf'],'patch.log');shutil.copy2(R/'out/t2643/F4.nacp',O/'F4.nacp');run(['/opt/devkitpro/tools/bin/elf2nro',O/'switch-nx2.elf',O/'F4-V1-T2592-T2698-ME1.nro','--nacp='+str(O/'F4.nacp')],'elf2nro.log');run(['python3',W/'scripts/check_nro.py',O/'F4-V1-T2592-T2698-ME1.nro',O/'switch-nx2.elf'],'check_nro.log')
for p,h in selected.items():assert sha(p)==h,p
art={n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['switch.elf','switch-nx2.elf','switch.map','F4-V1-T2592-T2698-ME1.nro']};(O/'verification.json').write_text(json.dumps(dict(task='T2702',status='LINK_CHECK_NRO_PASS_QEMU_REVIEW_ISA_PENDING',artifacts=art,identity_sha256=sha(O/'identity.json')),indent=2)+'\n');print(json.dumps(art),flush=True)
