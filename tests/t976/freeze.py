import hashlib,json,subprocess,datetime,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];T=R/'tests/t976';W=Path('/mnt/v/masseffect/me1-sw2/out/t976')
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
adb=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
assert not (W/'preregistration.json').exists()
env=json.loads(Path('/mnt/c/Users/halco/AppData/Local/Temp/t937-20261129-080446/plan.json').read_text())['environment']
remote=subprocess.check_output(adb+['shell','sha256sum /data/local/tmp/me1-bank/guest_image.bin /data/local/tmp/me1-bank/manifest-t969.json /data/local/tmp/me1-bank/lift-host-t976; cat /proc/self/cpuset; ps -A | grep lift-host; true'],text=True)
(W/'frozen-remote-identity.txt').write_text(remote)
pins={str(p):sha(p) for p in sorted(T.glob('*')) if p.is_file()}
for p in [R/'out/t976/build.json',W/'clock-probe.txt',W/'frozen-remote-identity.txt',W/'validation01/result.json',Path('/home/icasula/e2-t897-equivalence/out/t945/receipt.json')]:pins[str(p)]=sha(p)
policy=dict(environment=env,instrumentation='T899 plus exact boundary CLOCK_THREAD_CPUTIME_ID T976, common control/candidate',inputs='no physical input injection; captured pad reads preserved',resource_provenance='T945 verified game tree reused in place; no game upload or modification',boundary='principal first dispatch observing flip30/150, inside common observer guard',thread_lifetime='in-process starttime plus independently polled proc task stat at both boundaries',thermal='record battery, zones, cpufreq and cpuset before each run; task sched migrations at boundaries; no policy changes',isolation='8 serial new processes, no profiler/sampler/debugger; no benchmark concurrency',observer_limit='two boundary records; overhead probe 10000 acquisitions; per-boundary monotonic brackets retained, previous boundary logging included in next CPU interval')
record=dict(task='T976',time_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),runs=['aa%02d'%i for i in range(1,9)],pair_order=['AB','BA','AB','BA'],timeout_seconds=60,environment=env,policy=policy,policy_sha256=hashlib.sha256(json.dumps(policy,sort_keys=True).encode()).hexdigest(),protocol_sha256=sha(T/'protocol.json'),pins=pins,binary_sha256=json.loads((R/'out/t976/build.json').read_text())['binary_sha256'],failure='retain all failures; no selective replacement; new whole batch requires separate preregistration',cooldown_seconds=10)
(W/'preregistration.json').write_text(json.dumps(record,indent=2)+'\n')
print('FROZEN',sha(W/'preregistration.json'))
