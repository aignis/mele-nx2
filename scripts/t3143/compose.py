"""Compose four T3140 overlap objects on the physical F4/T2592 control."""
from pathlib import Path
import subprocess,json,hashlib,shutil,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3143';O.mkdir(exist_ok=True)
s=(W/'scripts/t3064/compose.py').read_text().split('producer=read(')[0].replace('t3064','t3143').replace('T3064','T3143');exec(compile(s,'compose-common','exec'))
base=read(O/'control-inputs.json');selected=base['selected'].copy();cmd=base['command'].copy();manifest=Path(sys.argv[1]);producer=read(manifest);assert producer==json.loads(subprocess.check_output(G+['show','c0f8c545:metadata/tasks/T3140/receipt.json']));rows=producer['objects'];pin=producer['source_commit']
assert {r['member'] for r in rows}=={'backend.cpp.o','lift_videoout.o','lift_render_job.o','lift_videocore_bridge.o'}
for row in rows:
 assert sha(row['path'])==row['sha256'] and sha(row['receipt'])==row['receipt_sha256'];rec=read(row['receipt'])
 for x in rec['sources']+rec['headers']:
  assert x['sha256_before']==x['sha256_after']==x['git_blob_sha256'];blob=subprocess.check_output(G+['show',pin+':'+x['git_path']]);assert hashlib.sha256(blob).hexdigest()==x['git_blob_sha256']
for p,h in selected.items():assert sha(p)==h,p
oldlib=next(p for p in selected if 'libvideocore-' in p);lib=O/'libvideocore-t3143.a';shutil.copyfile(oldlib,lib);ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';changes={};members=[]
for row in rows:
 if row['member']=='backend.cpp.o':subprocess.run([ar,'r',str(lib),row['path']],check=True)
 else:changes[next(p for p in selected if p.endswith('/'+row['member']))]=row['path']
names=subprocess.check_output([ar,'t',oldlib],text=True).splitlines();assert names==subprocess.check_output([ar,'t',str(lib)],text=True).splitlines()
for n in names:
 a=subprocess.check_output([ar,'p',oldlib,n]);b=subprocess.check_output([ar,'p',str(lib),n]);assert n=='backend.cpp.o' or a==b;members.append(dict(name=n,old_sha256=hashlib.sha256(a).hexdigest(),new_sha256=hashlib.sha256(b).hexdigest(),changed=a!=b))
assert sum(x['changed'] for x in members)==1;changes[oldlib]=str(lib)
for old,new in changes.items():del selected[old];selected[new]=sha(new)
(O/'delta.json').write_text(json.dumps(dict(task='T3143',producer_commit=pin,manifest=str(manifest),manifest_sha256=sha(manifest),rows=rows,changes=changes,members=members,control='out/t2643/identity.json',coverage='PARTIAL_DIAGNOSTIC; inherited conserved by hash only'),indent=2))
finish(O,[changes.get(p,p) for p in cmd],selected,'T3143-overlap')
(O/'receipt.json').write_text(json.dumps(dict(task='T3143',status='LINK_CHECK_NRO_PASS_REVIEW_ISA_PENDING',composition_commit=C,producer_commit=pin,control_sha256=base['control_sha256'],objects=rows,artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in [O/'switch.elf',O/'switch-nx2.elf',O/'switch.map',O/'T3143-overlap.nro']},coverage='PARTIAL_DIAGNOSTIC; no full inherited source-object accreditation',configuration='GFX_DIAG default OFF; physical measurement pending'),indent=2))

