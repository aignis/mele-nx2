"""Rebuild only the host libc object over T933/72; no link, dump copy or execution."""
import json,shutil,subprocess,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[2]; O=R/'out/t945'; O.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage('/mnt/c').free>=20_000_000_000
D=Path('/home/icasula/e1-t933-game-root/out/t933/delivery')
P=O/'project'
if not P.exists(): shutil.copytree(D/'project',P)
# Preserve frozen Linux adaptations, adding only the T945 host patch.
s=(R/'runtime/host/host_libc_patch.sed').read_text().split('# Host-only canonical spelling',1)[1]
p=P/'runtime/host/host_libc_patch.sed'; old=(D/'project/runtime/host/host_libc_patch.sed').read_text();p.write_text(old+'\n# Host-only canonical spelling'+s)
B=O/'build';B.mkdir(exist_ok=True)
cmd=json.loads((D/'commands.json').read_text())[0]['command']
cmd=[x.replace(str(D/'build'),str(B)) for x in cmd if not x.endswith('/lift_hle_platform.o')]
with (O/'build.log').open('w') as f:subprocess.run(cmd,cwd=P/'runtime/host',stdout=f,stderr=subprocess.STDOUT,check=True)
(O/'commands.json').write_text(json.dumps([dict(command=cmd,cwd=str(P/'runtime/host'))],indent=2)+'\n')
print('PASS host sw_libc_shims.o only')
