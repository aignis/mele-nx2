import json,hashlib,datetime,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[2];T=R/'tests/t984';W=Path('/mnt/v/masseffect/me1-sw2/out/t984');C=Path('/mnt/v/masseffect/me1-sw2/out/t976')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not (W/'preregistration.json').exists()
c=json.loads((C/'calibration.json').read_text());b=json.loads((R/'out/t984/build.json').read_text());caldigest=hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest()
assert c['calibration']=='CALIBRATED' and c['acceptance_threshold']==.15
assert json.loads((W/'validation01/result.json').read_text())['sealed']
assert b['observer_object_sha256']==sha('/home/icasula/e1-t976-thor-calibration/out/t976/capture.o')
runs=[dict(name='p%02d%s'%(i+1,label),variant=label) for i,order in enumerate(['AB','BA']*4) for label in order]
pins={str(f):sha(f) for f in T.iterdir() if f.is_file()}
for f in [R/'runtime/bare/libc_shims.c',R/'out/t984/build.json',C/'calibration.json',C/'preregistration.json',W/'validation01/result.json',R/'out/t984/tests-control/receipt.json',R/'out/t984/tests-candidate/receipt.json']:pins[str(f)]=sha(f)
record=dict(task='T984',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),runs=runs,pair_order=['AB','BA']*4,policy_sha256=c['policy_sha256'],protocol_sha256=c['protocol_sha256'],calibration_sha256=caldigest,threshold=.15,CI95_upper_accept=.85,environment=json.loads((C/'preregistration.json').read_text())['environment'],control_sha256=b['control_binary_sha256'],candidate_sha256=b['candidate_binary_sha256'],pins=pins,policy='Same frozen T976 observer, capture.o, input/environment, thermal/cpuset recording, passive harness, native VC mock and paced silent audio. Serial fresh processes; 10s cooldown; no profiler/debugger/concurrent bank. Intentional TERM only after seal; no selective replacement. Signature mismatch diagnostic only; no equivalent-work certification.',timeouts_seconds=60)
(W/'preregistration.json').write_text(json.dumps(record,indent=2)+'\n');print('FROZEN',sha(W/'preregistration.json'))
