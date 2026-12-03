"""Receive the exclusive E1 backend object; archive replacement and clean F4 links.
No device execution or FTP. Thor is an unchanged CPU control: renderer absent.
"""
from pathlib import Path
import hashlib,json,subprocess,shlex,os,shutil,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2495-compose22';B=Path('/tmp/me1-build/t2495');O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
G=['git','--git-dir='+str(R/'.git')]
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def run(cmd,name):
 with (O/name).open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True,cwd=B)
assert min(shutil.disk_usage(p).free for p in ['/mnt/c','/mnt/v','/tmp'])>40*1024**3
received=read(W/'metadata/tasks/T2486/candidate-evidence.json')
for n,x in received['files'].items():assert sha(R/'out/t2486'/n)==x['sha256'],n
rec=read(R/'out/t2486/backend.cpp.o.receipt.json');obj=R/'out/t2486/backend.cpp.o'
assert sha(obj)==rec['object']['sha256']
for x in rec['sources']+rec['headers']:
 assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
 assert hashlib.sha256(subprocess.check_output(G+['show',x['commit']+':'+x['git_path']])).hexdigest()==x['git_blob_sha256']
assert (W/'renderer/base133/layers/01/backend.cpp').read_bytes().replace(b'\r\n',b'\n')==subprocess.check_output(G+['show','1c0a009c:renderer/base133/layers/01/backend.cpp'])
old=R/'out/t2181-f2/libvideocore-f2.a';ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
members=subprocess.check_output([ar,'t',str(old)],text=True).splitlines();assert members.count('backend.cpp.o')==1
new=O/'libvideocore-22.a';assert not new.exists();shutil.copyfile(old,new)
run([ar,'r',str(new),str(obj)],'archive.log')
assert subprocess.check_output([ar,'t',str(new)],text=True).splitlines()==members
# Prove all other archive members are byte-identical, and new member is exact received object.
archive_rows=[]
for name in members:
 a=subprocess.check_output([ar,'p',str(old),name]);b=subprocess.check_output([ar,'p',str(new),name])
 assert b==(obj.read_bytes() if name=='backend.cpp.o' else a),name
 archive_rows.append(dict(member=name,old_sha256=hashlib.sha256(a).hexdigest(),new_sha256=hashlib.sha256(b).hexdigest()))
save(O/'archive-proof.json',dict(members=archive_rows,compile_receipt_sha256=sha(R/'out/t2486/backend.cpp.o.receipt.json')))
results={}
for target,base in [('switch',R/'out/t2438-f4-switch'),('thor',R/'out/t2438-f4-thor')]:
 out=O/target;out.mkdir(exist_ok=True);ident=read(base/'identity.json');selected=ident['selected'][target].copy();command=[v for t in ident['commands'][target] for v in (shlex.split(Path(t[1:]).read_text()) if t.startswith('@') else [t])]
 for p,h in selected.items():assert sha(p)==h,p
 changes={str(old):str(new)} if target=='switch' else {}
 if target=='switch':assert str(old) in selected;del selected[str(old)];selected[str(new)]=sha(new)
 else:assert not any('videocore' in p or Path(p).name=='backend.cpp.o' for p in selected)
 command=[changes.get(t,t) for t in command];command[command.index('-o')+1]=str(out/(target+'.elf'));command=[('-Wl,-Map,'+str(out/(target+'.map')) if t.startswith('-Wl,-Map,') else t) for t in command]
 assert {x for x in command if x.endswith(('.o','.a'))}==set(selected)
 save(out/'identity.json',dict(task='T2495',selected={target:selected},commands={target:command},replacements=changes,base_identity_sha256=sha(base/'identity.json'),delta51=False,renderer_linked=target=='switch'))
 (out/'run-link.sh').write_text('#!/bin/sh\nset -eu\ncd '+shlex.quote(str(out))+'\n'+shlex.join(command)+' > link.log 2>&1\n')
 assert not (out/(target+'.elf')).exists()
 if target=='switch':os.environ.update(read(base/'link-command.json')['env'])
 run(['sh',str(out/'run-link.sh')],target+'-link-driver.log')
 loads={x[5:].strip() for x in (out/(target+'.map')).read_text().splitlines() if x.startswith('LOAD ')};assert set(selected)<=loads
 if target=='switch':
  assert str(old) not in loads and ('libvideocore-22.a(backend.cpp.o)' in (out/'switch.map').read_text())
  run(['python3',str(W/'scripts/patch_replay_libgcc.py'),str(out/'switch.elf'),str(out/'switch-nx2.elf')],'patch.log')
  run(['/opt/devkitpro/tools/bin/elf2nro',str(out/'switch-nx2.elf'),str(out/'F4-22-ME1.nro'),'--nacp=/home/icasula/e2-t1582-compose133/runtime/switch/133-savedata-names-ME1.nacp'],'elf2nro.log')
  run(['python3',str(W/'scripts/check_nro.py'),str(out/'F4-22-ME1.nro'),str(out/'switch-nx2.elf')],'check_nro.log')
 for p,h in selected.items():assert sha(p)==h,p
 results[target]={p.name:sha(p) for p in out.iterdir() if p.suffix in ['.elf','.nro','.map']}
save(O/'verification.json',dict(task='T2495',status='LINK_CHECK_NRO_PASS_QEMU_PENDING',artifacts=results,archive_sha256=sha(new),E1_object_sha256=sha(obj),production_delta_vs_F4=['libvideocore-f2.a:backend.cpp.o only'],delta51=False,thor_limit='Unchanged CPU control; no renderer linked; cannot witness 2.2 or predict physical gain',tests_E1_repeated=False,device_executed=False))
print(json.dumps(results),flush=True)
