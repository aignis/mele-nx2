
import subprocess,json,hashlib,time,datetime
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t1086')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
calfile=Path('/mnt/v/masseffect/me1-sw2/out/t976/calibration.json')
assert sha(calfile)=='846bac2e23b140d2a07c0a02b5e45fcd5ccacb99135408f7982d0d313503d9df'
cal=json.loads(calfile.read_text());assert cal['calibration']=='CALIBRATED' and cal['acceptance_threshold']==0.15
prior=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t976/preregistration.json').read_text())
runs=[]
for i in range(8):
 order='AB' if i%2==0 else 'BA'
 for label in order:runs.append(dict(name='pair%02d%s'%(i+1,label),candidate=label=='B'))
pins={str(p):sha(p) for p in [*sorted((R/'tests/t1086').glob('*.py')),R/'tools/gen_dispatch_table.py',R/'tools/dispatch_hash.py',R/'tests/t976/protocol.json',R/'out/t1086/build.json',calfile]}
reg=dict(experiment={'lookup':'immutable_hash_for_B_binary_for_A','sampling':'unchanged reference atomic diagnostic','instrumentation':'unchanged exact control capture and observer','applied_before_guest':True,'runtime_selector':False,'selector_instructions_added':0,'selector_storage_added':0,'evidence':'default binary generation is byte-identical; .bss remains12 bytes; selection is a host build option only'},time=datetime.datetime.now(datetime.timezone.utc).isoformat(),runs=runs,pair_order=['AB','BA']*4,environment=prior['environment'],policy_sha256=cal['policy_sha256'],protocol_sha256=sha(R/'tests/t976/protocol.json'),calibration_sha256=hashlib.sha256(json.dumps(cal,sort_keys=True).encode()).hexdigest(),G=0.15,pins=pins,timeout_seconds=60,cooldown_seconds=10,exclusions='none; retain all; no replacement; all functional gates mandatory')
assert not (W/'preregistration.json').exists()
(W/'preregistration.json').write_text(json.dumps(reg,indent=2))
for run in runs:
 time.sleep(10)
 cmd=['python3',str(R/'tests/t1086/run.py'),'--attempt',run['name'],'--seconds','60','--aa']
 if run['candidate']:cmd+=['--candidate']
 log=W/(run['name']+'.log')
 with log.open('w') as f:p=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
 print(run['name'],p.returncode,flush=True)
print('BATCH_FINISHED',flush=True)
