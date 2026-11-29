import argparse,datetime,hashlib,json,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();w=a.out.resolve()
assert not (w/'preregistration.json').exists() and shutil.disk_usage('/mnt/c').free>=20_000_000_000
old=Path('/mnt/v/masseffect/me1-sw2/out/t976');prev=json.loads((old/'preregistration.json').read_text());m=json.loads((old/'build.json').read_text())
assert sha(old/'lift-host-t976')==m['binary_sha256']==json.loads((old/'receipt.json').read_text())['binary_sha256']
assert sha(old/'calibration.json')==json.loads((old/'receipt.json').read_text())['calibration_file_sha256']
assert prev['environment']['ME1_FAST_HLE']=='1' and prev['environment']['T84_MODE']=='passive'
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
cmd='date; ps -A; sha256sum /data/local/tmp/me1-bank/guest_image.bin /data/local/tmp/me1-bank/lift-host-t976 /data/local/tmp/me1-bank/manifest-t976.json /data/local/tmp/me1-bank/frame-snapshot; cat /proc/self/cpuset'
z=subprocess.run(adb+['shell',cmd],capture_output=True,text=True,check=True);(w/'frozen-remote-identity.txt').write_text(z.stdout)
assert m['binary_sha256'] in z.stdout and sha(old/'build.json') in z.stdout and sha(w/'frame-snapshot') in z.stdout
parent=Path('/home/icasula/e1-t969-thor-elf/out/t969/manifest.json');assert json.loads(parent.read_text())['image_sha256'] in z.stdout
assert not any('lift-host' in l for l in z.stdout.splitlines() if '/data/local/tmp/me1-bank/lift-host' not in l)
refs=[old/x for x in ['receipt.json','preregistration.json','calibration.json','calibration-digest.json','build.json']]+[parent]
(w/'recovered-receipts').mkdir()
for x in refs:shutil.copyfile(x,w/'recovered-receipts'/(('t969-' if x==parent else 't976-')+x.name))
pins={str(f):sha(f) for f in list(R.glob('*.py'))+list(R.glob('*.c'))+refs+[w/'frame-snapshot',w/'observer-build.json',w/'frozen-remote-identity.txt']}
limits=['Exact control72 Linux adaptation retained byte-for-byte; no runtime, codegen, FAST_HLE, execution or affinity policy changes.',
'Fresh 8-process AA only, four AB/BA/AB/BA pairs; flips1-30 warmup, principal first-dispatch30->150 measurement; 60 second timeout,10 second cooldown; all raw failures retained without selective replacement.',
'Primary main CLOCK_THREAD_CPUTIME_ID and secondary CLOCK_PROCESS_CPUTIME_ID, monotonic wall and rusage preserved. CPU% may exceed100%.120 flips are guest mock flips, not displayed Switch frames.',
'No benchmark concurrency, profiler, debugger or periodic task sampler. Two boundary-only native proc snapshots add observer load common to all runs; previous calibration is historical and cannot authorize this changed policy.',
'Thread CPU is polled /proc ticks (10ms) for persistent matching TID/starttime only. Each read monotonic bracket and boundary latency retained. Never impute CPU for disappeared, new or reused threads; residual includes exits, read skew and quantization. Roles are thread associations, not CPU spent inside role phases; aliases never double-count.',
'Snapshot descriptive timing limits: each begins within250ms of exact boundary, duration<=100ms. Record all violations. Frequencies and effective affinities are sampled at boundaries/preflight; no claim of invariant frequencies.',
'AA stability requires each pair ratio within[0.85,1.15] and paired log-Student95%CI within[0.90,1.10], separately for main,process and wall. G=max(0.15,3N),N=max symmetric pair/CI deviation, descriptive until work assessment; no candidate runs authorized here.',
'Coarse work bounds frozen: principal blocks,PM4 bytes,buffer count B/A within[0.90,1.10], event counts equal; checkpoints and strict signatures retained separately. Coarse bounds never certify equivalent work or justify normalizing away polling. MISMATCH is diagnostic, not alone a functional failure.',
'Functional gate ordered30->150 same principal lifetime, sealed capture,no guest faults,intentional termination only after seal. Missing samples reject calibration.',
'No whole replay, no harness savings as game savings,no CPU improvement,FPS,renderer/audio or Switch validation claim. Bank can only support explicitly scoped native comparisons after functional,noise and work review.']
record=dict(time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),runs=['aa%02d'%i for i in range(1,9)],pair_order=['AB','BA','AB','BA'],environment=prev['environment'],binary_sha256=m['binary_sha256'],snapshot_sha256=sha(w/'frame-snapshot'),prior_policy_sha256=prev['policy_sha256'],timeout_seconds=60,cooldown_seconds=10,limits=limits,pins=pins)
record['policy_sha256']=hashlib.sha256(json.dumps(dict(environment=record['environment'],limits=limits,snapshot_sha256=record['snapshot_sha256']),sort_keys=True).encode()).hexdigest()
save(w/'preregistration.json',record);print('FROZEN',sha(w/'preregistration.json'))
