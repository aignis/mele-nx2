"""Package four coherent consumers; preserve every other F4 member by hash. No NRO/upload."""
from pathlib import Path
import subprocess,json,hashlib,shutil
O=Path('/mnt/v/masseffect/me1-sw2/out/t2632');D=Path('/mnt/v/masseffect/me1-sw2/out/t2181-f2/libvideocore-f2.a');A=O/'libvideocore-t2632.a';ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(D)=='c39c5846ddac01e902a4a15c75c0e75d1e44a327c702003aa2bdfd1dbb838579'
d=json.loads((O/'objects.json').read_text());assert len(d['objects'])==11
for x in d['objects']:assert sha(x['path'])==x['sha256']
shutil.copy2(D,A);subprocess.run([ar,'r',str(A),*[x['path'] for x in d['objects']]],check=True);subprocess.run([ar,'s',str(A)],check=True)
members=subprocess.check_output([ar,'t',str(D)],text=True).splitlines();assert members==subprocess.check_output([ar,'t',str(A)],text=True).splitlines()
new={x['member']:x['sha256'] for x in d['objects']};checks=[]
for m in members:
 old=hashlib.sha256(subprocess.check_output([ar,'p',str(D),m])).hexdigest();actual=hashlib.sha256(subprocess.check_output([ar,'p',str(A),m])).hexdigest();assert actual==new.get(m,old),m
 checks.append(dict(member=m,old_sha256=old,new_sha256=actual,recompiled=m in new))
(O/'archive.json').write_text(json.dumps(dict(task='T2632',status='PASS_COHERENT_TARGETED_ARCHIVE',source_commit=d['source_commit'],baseline_path=str(D),baseline_sha256=sha(D),path=str(A),sha256=sha(A),members=checks,limits=['Eleven consumers rebuilt with generated receipts; inherited members preserved by hash, not newly accredited.','No R0/readback, final NRO/check_nro/ISA or physical validation; no upload.']),indent=2)+'\n')
print('PASS archive',len(members),'members;',len(new),'recompiled;',len(members)-len(new),'preserved by hash',sha(A))
