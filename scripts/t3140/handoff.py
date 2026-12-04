"""Verify object receipts, physical control identities and exact overlap delta."""
from pathlib import Path
import hashlib,json,subprocess,shlex
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3140-build';g=['git','--git-dir='+str(R/'.git')]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
j=lambda p:json.loads(Path(p).read_text())
h=j(R/'out/t3128/handoff.json');assert sha(R/'out/t3128/delta.patch')==h['delta_sha256']
c=j(O/'objects.json')['source_commit'];paths=h['changed_sources']
actual=subprocess.check_output(g+['diff',h['base_commit'],c,'--']+paths)
assert actual==(R/'out/t3128/delta.patch').read_bytes(), 'Productive delta differs'
control=j(R/'out/t3064/control.json')['control'];assert sha(R/control['path'])==control['sha256'];assert sha(R/control['identity_path'])==control['identity_sha256']
identity=j(R/control['identity_path'])['selected']['switch'];verified=[]
for path,expected in identity.items():
 assert sha(path)==expected,path
 verified.append(path)
objs=j(O/'objects.json')['objects'];subs=[]
for row in objs:
 assert sha(row['path'])==row['sha256'];rec=j(row['receipt']);assert rec['compile_returncode']==0
 assert rec['object']['sha256']==row['sha256']
 assert all(e['git_blob_sha256']==e['sha256_before']==e['sha256_after'] for e in rec['sources']+rec['headers'])
 name=row['member']
 if name=='backend.cpp.o':
  old=next(k for k in identity if 'libvideocore' in k);member=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',old,name]);oldsha=hashlib.sha256(member).hexdigest();assert sha(old)==identity[old]
  subs.append(dict(archive=old,archive_sha256=identity[old],member=name,old_member_sha256=oldsha,new=row['path'],new_sha256=row['sha256']))
 else:
  old=next(k for k in identity if k.endswith('/'+name));assert sha(old)==identity[old]
  subs.append(dict(old=old,old_sha256=identity[old],new=row['path'],new_sha256=row['sha256']))
result=dict(task='T3140',source_commit=c,patch_base=h['base_commit'],delta_sha256=h['delta_sha256'],exact_delta_verified=True,control=control,control_link='out/t2643/run-link.sh',control_inputs_verified=len(verified),objects=objs,substitutions=subs,configuration='GFX_DIAG OFF; inherit all other physical control inputs. Do not select T3064/T3089 archive or sampler.',validation='T3128 real-path QEMU and ASan/UBSan reused; generated Switch compilation receipts verified. No link/NRO/physical performance assertion.',inherited='Conserved control inputs by hash; not recompiled, source-to-object provenance incomplete for inherited objects.')
(O/'handoff.json').write_text(json.dumps(result,indent=2));print('PASS four object receipts, physical control hashes, exact T3128 delta')
