from pathlib import Path
import hashlib,json,subprocess,shlex,os,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2656';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
read=lambda p:json.loads(Path(p).read_text())
def save(n,x):(O/n).write_text(json.dumps(x,indent=2)+'\n')
def run(c,n):
 with(O/n).open('w')as f:subprocess.run(list(map(str,c)),cwd=O,check=True,stdout=f,stderr=subprocess.STDOUT)
b=read(R/'out/t2608/final/identity.json');selected=b['selected']['switch'].copy();cmd=b['commands']['switch'].copy();rows=read(O/'objects.json')['objects'];assert len(rows)==11
for x in rows:assert sha(x['path'])==x['sha256']and sha(x['receipt'])==x['receipt_sha256'];assert read(x['receipt'])['compile_returncode']==0
oldlib=str(R/'out/t2608/libvideocore-t2608.a');newlib=str(O/'libvideocore-t2656.a');ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';members=[x for x in rows if x['member']in ['backend.cpp.o','src__video_core__amdgpu__liverpool.cpp.o']];assert len(members)==2
shutil.copy2(oldlib,newlib);subprocess.run([ar,'r',newlib,*[x['path']for x in members]],check=True);subprocess.run([ar,'s',newlib],check=True)
# Archive membership and every untouched member are preserved exactly.
checks=[];before=subprocess.check_output([ar,'t',oldlib],text=True).splitlines();assert before==subprocess.check_output([ar,'t',newlib],text=True).splitlines();changes={x['member']:x['sha256']for x in members}
for n in before:
 h=hashlib.sha256(subprocess.check_output([ar,'p',oldlib,n])).hexdigest();v=hashlib.sha256(subprocess.check_output([ar,'p',newlib,n])).hexdigest();assert v==changes.get(n,h);checks.append(dict(member=n,old=h,new=v))
save('archive.json',dict(path=newlib,sha256=sha(newlib),members=checks))
repl={oldlib:newlib};added=[]
for x in rows:
 if x in members:continue
 old=[p for p in selected if Path(p).name==x['member']]
 if old:assert len(old)==1;repl[old[0]]=x['path']
 else:assert x['member']=='t2624_trace.o';added.append(x['path'])
for p,h in selected.items():assert sha(p)==h
selected={repl.get(p,p):(sha(repl[p])if p in repl else h)for p,h in selected.items()};selected.update({p:sha(p)for p in added});cmd=[repl.get(p,p)for p in cmd];cmd[cmd.index('-o'):cmd.index('-o')]=added
# Keep the functional flip driver; resolve the original libvulkan INPUT script explicitly.
driver=str(R/'out/121-memory-recovery-prepared/driver/lib/libouncevk.a');assert sha(driver)=='0860cb732797d06236708c195934a1a0a601d0e3468bffd5e245eb79727cfa1f'
if '-lvulkan'in cmd:
 i=cmd.index('-lvulkan');cmd[i:i+1]=[driver,'-lstdc++','-lm'];selected[driver]=sha(driver)
cmd[cmd.index('-o')+1]=str(O/'switch.elf');cmd=[('-Wl,-Map,'+str(O/'switch.map')if p.startswith('-Wl,-Map,')else p)for p in cmd]
assert {p for p in cmd if p.endswith(('.o','.a'))}==set(selected)
os.environ.update(read(R/'out/t2438-f4-switch/link-command.json')['env']);save('identity.json',dict(task='T2663',composition='T2656',base='1fb432c756e432b4e9793eef3c970dae8cc1c2aa',selected={'switch':selected},commands={'switch':cmd},replacements=repl,added=added,driver_sha256=sha(driver),source_commit=read(O/'objects.json')['source_commit']))
(O/'run-link.sh').write_text('#!/bin/sh\nset -eu\n'+shlex.join(cmd)+'\n');assert not(O/'switch.elf').exists();run(cmd,'link.log')
loads={l[5:].strip()for l in (O/'switch.map').read_text().splitlines()if l.startswith('LOAD ')};assert set(selected)<=loads
run(['python3',W/'scripts/patch_replay_libgcc.py',O/'switch.elf',O/'switch-nx2.elf'],'patch.log')
shutil.copy2(R/'out/t2647/F4.nacp',O/'F4.nacp');run(['/opt/devkitpro/tools/bin/elf2nro',O/'switch-nx2.elf',O/'F4-22-flip-trace-ME1.nro','--nacp='+str(O/'F4.nacp')],'elf2nro.log')
run(['python3',W/'scripts/check_nro.py',O/'F4-22-flip-trace-ME1.nro',O/'switch-nx2.elf'],'check_nro.log')
for p,h in selected.items():assert sha(p)==h
save('verification.json',dict(status='LINK_CHECK_NRO_PASS_QEMU_ISA_REVIEW_PENDING',artifacts={n:dict(sha256=sha(O/n),bytes=(O/n).stat().st_size)for n in ['switch.elf','switch-nx2.elf','switch.map','F4-22-flip-trace-ME1.nro']}));print(json.dumps(read(O/'verification.json')),flush=True)
