"""Validate complete coherent object selection for E2; no link or runtime claim."""
from pathlib import Path
import json,hashlib,subprocess
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3493';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
backend=json.loads((O/'objects.json').read_text());backend['consumers']='Use delivery.json complete selection including four rebuilt consumers'; rebuilt=json.loads((O/'closure.json').read_text()); selected={r['member']:r for r in json.loads((R/'out/t3376/objects.json').read_text())['objects'] if r['enabled']==1};selected.update({r['member']:r for r in rebuilt});selected['backend.cpp.o']=backend
family={'blackbox116.h','commands116.h','capture116.h','render116.h','t8_frame_profile.h','lift_vc_profile.h','t8_fps_hud.h'};seen={};proof=[]
for member,row in selected.items():
 assert sha(row['path'])==row['sha256'];assert sha(row['receipt'])==row['receipt_sha256'];rec=json.loads(Path(row['receipt']).read_text())
 for h in rec['headers']:
  gp=h.get('git_path','')
  if Path(gp).name in family:
   assert h['git_blob_sha256']==h['sha256_before']==h['sha256_after'];key=gp;old=seen.setdefault(key,h['sha256_before']);assert old==h['sha256_before'],(member,key)
 assert rec['object']['sha256']==row['sha256'];proof.append(dict(member=member,sha256=row['sha256']))
assert json.loads((O/'bank.json').read_text())['status']=='PASS_DIRECTED_RECORDING_AND_FORWARDING'
d=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-drC',backend['path']],text=True);assert 'R_AARCH64_CALL26\tlift_diag_enabled' in d or 'lift_diag_enabled' in d
(O/'backend-guard.txt').write_text('\n'.join(l for l in d.splitlines() if 'lift_diag_enabled' in l)+'\n')
result=dict(task='T3493',status='PASS_SWITCH_OBJECTS_DIRECTED_TESTS_CONTRACTS',backend=backend,objects=list(selected.values()),rebuilt_consumers=len(rebuilt),shared_contract_headers_consistent=True,proof=proof,limits=['No NRO link, QEMU graphics or physical performance PASS','Select objects only: branch pins control headers for compilation; do not revert integration sources'],recipe=['scripts/t3493/build.py','scripts/t3493/bank.py','scripts/t3493/closure.py','scripts/t3493/verify.py'])
(O/'delivery.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS',len(selected),'coherent consumers, backend exports, OFF/ON directed tests')
