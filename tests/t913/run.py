"""Four diagnostic exact72 A/A pairs, after freezing the externally supplied T912 protocol."""
import argparse,fcntl,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/t899'))
from integrate import space
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--protocol',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
p.add_argument('--execute',action='store_true')
a=p.parse_args()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
a.out.mkdir(parents=True,exist_ok=True)
protocol=a.protocol.read_bytes()
assert protocol.strip(),'empty protocol'
frozen=a.out/'protocol-t912.frozen'
if frozen.exists():assert frozen.read_bytes()==protocol,'protocol modified after freeze'
else:
 with frozen.open('xb') as f:f.write(protocol)
plan=dict(protocol_path=str(a.protocol.resolve()),protocol_sha256=sha(frozen),pairs=4,runs=8,
 window=[30,150],reference='72 exact 885e9288',fast_hle=1,seed=101,affinity=[0,1],
 collector='T899 unchanged',replay=False,temporal_traces=False,
 gain_claim=False,equivalence_claim=False,posthoc_thresholds=False)
plan_path=a.out/'plan.json'
if plan_path.exists():assert json.loads(plan_path.read_text())==plan
else:plan_path.write_text(json.dumps(plan,indent=2))
if not a.execute:
 print(json.dumps(dict(status='PREPARED_PROTOCOL_FROZEN',plan=str(plan_path))));sys.exit()
bank=open('/home/icasula/qemu-bank.lock','a+')
while True:
 try:fcntl.flock(bank,fcntl.LOCK_EX|fcntl.LOCK_NB);break
 except BlockingIOError:print('WAIT_BANK',flush=True);time.sleep(5)
space()
manifest=ROOT/'out/t899/integration-03/build/build.json'
b=json.loads(manifest.read_text())
assert b['corpus_count']==466 and '885e9288' in b['profile']
for path,expected in [(b['binary'],b['binary_sha256']),(b['image'],b['image_sha256'])]:
 assert sha(path)==expected,path
for obj in b['objects']:assert sha(obj['path'])==obj['sha256'],obj['path']
symbols=subprocess.check_output(['aarch64-linux-gnu-nm',b['binary']],text=True)
assert not any(x in symbols for x in ['t907_','t911_','__wrap_lift_fast_timecounter'])
assert sha(frozen)==plan['protocol_sha256']
identity=dict(build_manifest=str(manifest),build_manifest_sha256=sha(manifest),
 binary_sha256=b['binary_sha256'],image_sha256=b['image_sha256'],verified_objects=len(b['objects']),
 protocol_sha256=sha(frozen),runner_sha256=sha(ROOT/'tests/t886/run72.py'))
(a.out/'identity.json').write_text(json.dumps(identity,indent=2))
env={k:v for k,v in os.environ.items() if not k.startswith(('T907_','T911_','ME1_','T84_'))}
env['T899_BANK_FD']=str(bank.fileno())
results=[]
for pair in range(1,5):
 space();assert sha(frozen)==plan['protocol_sha256']
 target=a.out/f'pair-{pair}'
 cmd=[sys.executable,str(ROOT/'tests/t886/run72.py'),'--build',str(manifest),'--out',str(target),'--runs','2']
 with (a.out/f'pair-{pair}.runner.log').open('x') as log:
  q=subprocess.run(cmd,env=env,stdout=log,stderr=subprocess.STDOUT,pass_fds=(bank.fileno(),))
 results.append(dict(pair=pair,returncode=q.returncode,path=str(target)))
 (a.out/'acquisition.json').write_text(json.dumps(dict(status='DIAGNOSTIC_ONLY',pairs=results),indent=2))
 print(json.dumps(results[-1]),flush=True);space()
 if q.returncode:raise RuntimeError('runner failed; retained attempt')
 summary=json.loads((target/'summary.json').read_text())
 if any(x['conflicts'] for x in summary['runs']):raise RuntimeError('exclusivity violation; retained attempt')
 for case in [target/'1',target/'2']:
  command=json.loads((case/'command.json').read_text())
  assert 'ME1_FAST_HLE=1' in command
  assert not any('T907_' in x or 'T911_' in x or 'ME1_SAMPLE_MS=' in x or x=='-g' for x in command)
  assert not any(tag in (case/'qemu.log').read_text() for tag in ['T907_TIME','T911_OBS','HOST_SAMPLE'])
bank.close()
print('EIGHT_RUNS_RETAINED_DIAGNOSTIC_ONLY',flush=True)
