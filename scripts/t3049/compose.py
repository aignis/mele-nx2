from pathlib import Path
import subprocess,json,hashlib,shutil,shlex,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3049';O.mkdir(exist_ok=True);F=O/'inputs';F.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)];C=subprocess.check_output(G+['rev-parse','HEAD'],text=True).strip();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text());os.environ.update(read(R/'out/t2438-f4-switch/link-command.json')['env'])
def run(cmd,path):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);path.write_text(p.stdout+p.stderr);assert p.returncode==0,(path,p.stderr[-2000:]);return p
def finish(D,cmd,selected,name):
 D.mkdir(exist_ok=True);cmd=cmd.copy();cmd[cmd.index('-o')+1]=str(D/'switch.elf');cmd=[('-Wl,-Map,'+str(D/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
 for p,h in selected.items():assert sha(p)==h,p
 (D/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');(D/'identity.json').write_text(json.dumps(dict(task='T3049',commit=C,base='d756acd9ad3ba0cab0877cafb0dec3c987e0f774',selected=selected,command=cmd,coverage='PARTIAL_DIAGNOSTIC; inherited objects conserved by hash only; review/ISA pending'),indent=2))
 run(cmd,D/'link.log');print(name,'LINK PASS',flush=True)
 initial=read(D/'identity.json');(D/'identity.initial.json').write_text(json.dumps(initial,indent=2))
 loads=[l[5:].strip() for l in (D/'switch.map').read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'];initial['selected']={p:sha(p)for p in loads};initial['toolchain']={'path':cmd[0],'sha256':sha(cmd[0])};initial['producer_check']='See out/t3049/provenance.json and delta.json; seven generated compiler receipts';(D/'identity.json').write_text(json.dumps(initial,indent=2))
 run(['python3',W/'scripts/patch_replay_libgcc.py',D/'switch.elf',D/'switch-nx2.elf'],D/'patch.log')
 nacp=R/'out/t2643/F4.nacp';run(['/opt/devkitpro/tools/bin/elf2nro',D/'switch-nx2.elf',D/(name+'.nro'),'--nacp='+str(nacp)],D/'elf2nro.log')
 run(['python3',W/'scripts/check_nro.py',D/(name+'.nro'),D/'switch-nx2.elf'],D/'check_nro.log')
 (D/'verification.json').write_text(json.dumps(dict(status='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING',artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size)for p in [D/'switch.elf',D/'switch-nx2.elf',D/(name+'.nro')]}),indent=2));print(name,'CHECK_NRO PASS',flush=True)


base=read(R/'out/t2760-final/identity.json');selected=base['selected'].copy();cmd=base['command'].copy()
rows=read(R/'out/t3049-build/objects.json')['objects'];final=read(R/'out/t3049-capture-final/objects.json')['objects'][0];rows=[final if r['member']=='r0v3_capture.o' else r for r in rows];changes={};members={}
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
libold=next(p for p in selected if p.endswith('/libvideocore-t2760.a'));lib=O/'libvideocore-t3049.a';shutil.copy2(libold,lib)
for row in rows:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
 if row['member'].startswith('src__'):
  old=subprocess.check_output([ar,'p',libold,row['member']]);members[row['member']]=dict(old_sha256=hashlib.sha256(old).hexdigest(),new_sha256=row['sha256']);subprocess.run([ar,'r',str(lib),row['path']],check=True)
 else:
  old=next((p for p in selected if p.endswith('/'+row['member'])),None)
  if old:changes[old]=row['path']
  else:cmd.insert(1,row['path']);selected[row['path']]=row['sha256']
changes[libold]=str(lib)
for old,new in changes.items():
 assert sha(old)==selected[old];del selected[old];selected[new]=sha(new)
cmd=[changes.get(p,p) for p in cmd]
original=subprocess.check_output([ar,'t',libold],text=True).splitlines();after=subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();assert original==after
for name in original:
 a=subprocess.check_output([ar,'p',libold,name]);b=subprocess.check_output([ar,'p',str(lib),name]);assert name in members or a==b
save=dict(task='T3049',base='d756acd9ad3ba0cab0877cafb0dec3c987e0f774',changes=changes,members=members,unchanged_archive_members=len(original)-len(members),objects=rows)
(O/'delta.json').write_text(json.dumps(save,indent=2))
finish(O,cmd,selected,'T3049-CP-capture')
