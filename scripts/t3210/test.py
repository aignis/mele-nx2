from pathlib import Path
import json,shutil
from audit import audit,R,sha
O=R/'out/t3210-self';O.mkdir(exist_ok=True)
old=R/'out/t2643/sw_libc_shims.o';obj=O/'same-content-new-input.o';shutil.copyfile(old,obj)
mapfile=O/'relocated.map';mapfile.write_text((R/'out/t2643/switch.map').read_text().replace(str(old),str(obj)))
report=R/'out/t2643/isa/sw_libc_shims-input.json';proofs={sha(obj):dict(report=str(report),report_sha256=sha(report))}
r=audit(R/'out/t2643/switch-nx2.elf',mapfile,R/'out/t2643/F4-V1-T2592-ME1.nro',R/'out/t2643/check_nro.log',proofs,out=O/'relocated')
assert r['changed_inputs']==1 and len(r['contributions'])==1 and r['contributions'][0]['spans']
r['status']='PASS_SELF_TEST_ONLY_NOT_CANDIDATE';(O/'test.json').write_text(json.dumps(r,indent=2));print('PASS retained linked sections reconstructed and ISA audited; accredited input proof reused; control artifacts only')
