"""Clean composition of three frozen T3116 objects on exact T3084 inputs."""
from pathlib import Path
import subprocess,json,hashlib,shutil,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3125';O.mkdir(exist_ok=True)
s=(W/'scripts/t3064/compose.py').read_text().split('producer=read(')[0].replace('t3064','t3125').replace('T3064','T3125');exec(compile(s,'compose-common','exec'))
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3
pin='d8dbf9b855251d6f257b1ab73c219ca0e25c6d51';raw=subprocess.check_output(G+['show',pin+':metadata/tasks/T3116/receipt.json']);(O/'producer.pinned.json').write_bytes(raw);prod=json.loads(raw)
assert sha(R/'out/t3116/objects.json')==prod['composition']['objects_sha256'];assert sha(R/'out/t3116/test.json')==prod['tests']['sha256']
for p,h in prod['production_blob_sha256'].items():assert hashlib.sha256(subprocess.check_output(G+['show',C+':'+p])).hexdigest()==h,p
q=read(R/'out/t3116/test.json');assert q['status']=='PASS_QEMU' and len(q['rows'])==10
for row in q['rows']:
 assert row['status']=='PASS'
 if 'evidence' in row:assert sha(row['evidence'])==row['sha256']
(O/'qemu-reused.json').write_text(json.dumps(dict(status='PASS_IDENTICAL_PRODUCTION_SOURCES',receipt='out/t3116/test.json',sha256=sha(R/'out/t3116/test.json'),modes=q['rows']),indent=2))
base=read(R/'out/t3084/identity.json');selected=base['selected'].copy();cmd=base['command'].copy();rows=read(R/'out/t3116/objects.json')['objects'];changes={};ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
assert {r['member'] for r in rows}=={'src__video_core__amdgpu__liverpool.cpp.o','r0v3_capture.o','t3039_cpu_sample.o'}
oldlib=next(p for p in selected if 'libvideocore-' in p);lib=O/'libvideocore-t3125.a';assert sha(oldlib)==selected[oldlib];shutil.copyfile(oldlib,lib);members=[]
for row in rows:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256'];rec=read(row['receipt'])
 for x in rec['sources']+rec['headers']:
  assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256']
  b=subprocess.check_output(G+['show',prod['source_commit']+':'+x['git_path']]);assert hashlib.sha256(b).hexdigest()==x['git_blob_sha256'],x['git_path']
 if row['member']=='src__video_core__amdgpu__liverpool.cpp.o':subprocess.run([ar,'r',str(lib),row['path']],check=True)
 else:changes[next(p for p in selected if p.endswith('/'+row['member']))]=row['path']
names=subprocess.check_output([ar,'t',oldlib],text=True).splitlines();assert names==subprocess.check_output([ar,'t',str(lib)],text=True).splitlines()
for n in names:
 a=subprocess.check_output([ar,'p',oldlib,n]);b=subprocess.check_output([ar,'p',str(lib),n]);assert n=='src__video_core__amdgpu__liverpool.cpp.o' or a==b
 members.append(dict(name=n,old_sha256=hashlib.sha256(a).hexdigest(),new_sha256=hashlib.sha256(b).hexdigest(),changed=a!=b))
assert sum(x['changed'] for x in members)==1;changes[oldlib]=str(lib)
for old,new in changes.items():assert sha(old)==selected[old];del selected[old];selected[new]=sha(new)
(O/'delta.json').write_text(json.dumps(dict(task='T3125',rows=rows,changes=changes,members=members,base='out/t3084/identity.json',base_sha256=sha(R/'out/t3084/identity.json'),coverage='PARTIAL_DIAGNOSTIC; inherited conserved by hash only'),indent=2))
finish(O,[changes.get(p,p) for p in cmd],selected,'T3125-manual-ticket-cpu')
