from pathlib import Path
import subprocess,json,hashlib,shutil,shlex,os
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3064';O.mkdir(exist_ok=True);F=O/'inputs';F.mkdir(exist_ok=True)
G=['git','--git-dir='+str(R/'.git/worktrees/t2432-collector'),'--work-tree='+str(W)];C=subprocess.check_output(G+['rev-parse','HEAD'],text=True).strip();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text());os.environ.update(read(R/'out/t2438-f4-switch/link-command.json')['env'])
def run(cmd,path):
 p=subprocess.run(list(map(str,cmd)),capture_output=True,text=True);path.write_text(p.stdout+p.stderr);assert p.returncode==0,(path,p.stderr[-2000:]);return p
def finish(D,cmd,selected,name):
 D.mkdir(exist_ok=True);cmd=cmd.copy();cmd[cmd.index('-o')+1]=str(D/'switch.elf');cmd=[('-Wl,-Map,'+str(D/'switch.map')if x.startswith('-Wl,-Map,')else x)for x in cmd]
 for p,h in selected.items():assert sha(p)==h,p
 (D/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');(D/'identity.json').write_text(json.dumps(dict(task='T3064',commit=C,base='066e7c20250f696e261d3f3d16c09e23a7d1577b',selected=selected,command=cmd,coverage='PARTIAL_DIAGNOSTIC; inherited objects conserved by hash only; review/ISA pending'),indent=2))
 run(cmd,D/'link.log');print(name,'LINK PASS',flush=True)
 initial=read(D/'identity.json');(D/'identity.initial.json').write_text(json.dumps(initial,indent=2))
 loads=[l[5:].strip() for l in (D/'switch.map').read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'];initial['selected']={p:sha(p)for p in loads};initial['toolchain']={'path':cmd[0],'sha256':sha(cmd[0])};initial['producer_check']='See out/t3064/provenance.json and delta.json; T3059 backend generated compiler receipt';(D/'identity.json').write_text(json.dumps(initial,indent=2))
 run(['python3',W/'scripts/patch_replay_libgcc.py',D/'switch.elf',D/'switch-nx2.elf'],D/'patch.log')
 nacp=R/'out/t2643/F4.nacp';run(['/opt/devkitpro/tools/bin/elf2nro',D/'switch-nx2.elf',D/(name+'.nro'),'--nacp='+str(nacp)],D/'elf2nro.log')
 run(['python3',W/'scripts/check_nro.py',D/(name+'.nro'),D/'switch-nx2.elf'],D/'check_nro.log')
 (D/'verification.json').write_text(json.dumps(dict(status='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING',artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size)for p in [D/'switch.elf',D/'switch-nx2.elf',D/(name+'.nro')]}),indent=2));print(name,'CHECK_NRO PASS',flush=True)



producer=read(R/'out/t3059-v2/receipt.json') if (R/'out/t3059-v2/receipt.json').exists() else json.loads(subprocess.check_output(G+['show','89d7882e:metadata/tasks/T3059/receipt.json']))
row=producer['switch_objects'][0];assert row['member']=='backend.cpp.o';assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256']
base=read(R/'out/t2643/identity.json');selected=base['selected']['switch'].copy();cmd=base['commands']['switch'].copy();ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
old=next(p for p in selected if p.endswith('/libvideocore-f2.a'));lib=O/'libvideocore-t3064.a';assert sha(old)==selected[old];shutil.copy2(old,lib)
subprocess.run([ar,'r',str(lib),row['path']],check=True)
names=subprocess.check_output([ar,'t',old],text=True).splitlines();assert names==subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();members=[]
for name in names:
 a=subprocess.check_output([ar,'p',old,name]);b=subprocess.check_output([ar,'p',str(lib),name]);assert name=='backend.cpp.o' or a==b
 members.append(dict(name=name,old_sha256=hashlib.sha256(a).hexdigest(),new_sha256=hashlib.sha256(b).hexdigest(),changed=a!=b))
assert sum(x['changed'] for x in members)==1
replacement={old:str(lib)};del selected[old];selected[str(lib)]=sha(lib);cmd=[replacement.get(x,x) for x in cmd]
assert not any('r0v3_capture.o' in x or 't3018_profile.o' in x or 't3039_cpu_sample.o' in x for x in cmd)
(O/'delta.json').write_text(json.dumps(dict(task='T3064',control='out/t2643/F4-V1-T2592-ME1.nro',producer_commit='89d7882e0ab1d2ef069ad38442e37f8b4d78d6f8',backend=row,changes=replacement,members=members,configuration='GFX_DIAG default OFF; no CP collector linked; present trace always active with no config'),indent=2))
finish(O,cmd,selected,'T3064-present-waits')
