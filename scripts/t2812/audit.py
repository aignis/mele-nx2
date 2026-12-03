"""Read-only progress audit; never launches guest, profiler, recovery, or compilation."""
from pathlib import Path
import json,subprocess,hashlib,datetime
O=Path('V:/masseffect/me1-sw2/out/t2806');D=O.parent/'t2812';D.mkdir(exist_ok=True)
s=json.loads((O/'supervisor.json').read_text());chain=json.loads((O/'chain-supervisor.json').read_text());utc=datetime.datetime.now(datetime.timezone.utc)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert s['state']=='RUNNING' and chain['state']=='RUNNING'
assert (utc-datetime.datetime.fromisoformat(s['utc'])).total_seconds()<20
processes={}
for role,pid in [('chain',chain['pid']),('runner',s['pid']),('window',s['child'])]:
 p=subprocess.run(['powershell','-NoProfile','-Command',f'Get-Process -Id {int(pid)} -ErrorAction Stop | Select-Object Id,CPU | ConvertTo-Json -Compress'],capture_output=True,text=True,check=True);processes[role]=json.loads(p.stdout)
valid={}
for i in range(s['completed']):
 d=O/f"pair-run-{i}-{'on' if i%2 else 'off'}";assert json.loads((d/'result.json').read_text())['failure'] is None
 valid[str(i)]={n:sha(d/n) for n in ['result.json','startup-proof.json','snapshots.jsonl','clocks.jsonl','thor-manifest.json']}
d=O/f"pair-run-{s['run']}-{s['mode']}";tail=(d/'run.stdout').read_text().splitlines()[-4:]
x=dict(task='T2812',status='LIVE_NO_RECOVERY_NEEDED',utc=utc.isoformat(),supervisor=s,chain=chain,processes=processes,active_log_tail=tail,completed_hashes=valid,measurement_interrupted=False,new_load=False,limit='T2809: Thor math name dispatch differs from Switch direct-ID dispatch. Thor outcome is not Switch improvement evidence.',finalizer_commit='d58d7831',bank_correction='Pending Investigator recommendation; no implementation or measurement started')
(D/'audit.json').write_text(json.dumps(x,indent=2)+'\n');print(json.dumps(dict(status=x['status'],completed=s['completed'],active=s['run'],tail=tail)))
