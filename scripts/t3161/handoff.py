"""Verify object receipts, physical control identities and exact overlap delta."""
from pathlib import Path
import hashlib,json,subprocess,shlex
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3161-build';g=['git','--git-dir='+str(R/'.git')]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
j=lambda p:json.loads(Path(p).read_text())
c=j(O/'objects.json')['source_commit'];base='5a10821bcd5d474e1d45367f2e42b6f2a0dc9a53'
paths=[p for p in subprocess.check_output(g+['diff','--name-only',base,c],text=True).splitlines() if p.startswith(('renderer/','runtime/'))]
actual=subprocess.check_output(g+['diff',base,c,'--']+paths);(O/'delta.patch').write_bytes(actual)
h={'base_commit':base,'delta_sha256':sha(O/'delta.patch')}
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
result=dict(task='T3161',source_commit=c,patch_base=h['base_commit'],delta_sha256=h['delta_sha256'],producer_delta_recorded=True,control=control,control_link='out/t2643/run-link.sh',control_inputs_verified=len(verified),objects=objs,substitutions=subs,configuration='Control defaults GFX_DIAG OFF; record actual joint diagnostic settings; no performance comparison. Joint capture composition: retain E3 changes in any overlapping member; these objects alone are T3150 producer only.',validation='T3150 coherent snapshot QEMU reused; generated Switch compilation receipts verified. No link/NRO/physical performance assertion.',inherited='Conserved control inputs by hash; not recompiled, source-to-object provenance incomplete for inherited objects.')
(O/'handoff.json').write_text(json.dumps(result,indent=2));print('PASS three T3150 object receipts and physical control hashes; main-boundary/E3 composition pending')
