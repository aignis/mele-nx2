"""Reduce completed serial pairs, preserve evidence and publish the isolated delivery."""
from pathlib import Path
import subprocess,sys,json,hashlib,datetime,statistics,re,shutil
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2825';M=W/'metadata/tasks/T2825'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd):
 p=subprocess.run(list(map(str,cmd)),cwd=W,text=True,capture_output=True)
 if p.returncode:raise RuntimeError(dict(command=list(map(str,cmd)),rc=p.returncode,stdout=p.stdout,stderr=p.stderr))
 return p.stdout
assert json.loads((O/'supervisor.json').read_text())['state']=='COMPLETE'
disk=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_bytes={p:shutil.disk_usage(p+':/').free for p in ['C','V']},df=run(['wsl','-d','Ubuntu','--','df','-h','/']),vhdx_status='HKCU Lxss unavailable in this execution account; no VHDX operation performed.')
(O/'disk.json').write_text(json.dumps(disk,indent=2)+'\n')
run([sys.executable,W/'scripts/t2825/evaluate.py',O]);x=json.loads((O/'evaluation.json').read_text())
clocks=[]
for i in range(16):
 d=O/f"pair-run-{i}-{'on' if i%2 else 'off'}";policies={}
 for line in (d/'clocks.jsonl').read_text().splitlines():
  obs=json.loads(line)['observed']
  for policy,value in re.findall(r'CPU:/sys/devices/system/cpu/cpufreq/(policy\d+)\s+(\d+)',obs):policies.setdefault(policy,[]).append(int(value))
 clocks.append(dict(run=i,mode='on' if i%2 else 'off',policies={p:dict(median=statistics.median(v),min=min(v),max=max(v),samples=len(v),values=sorted(set(v))) for p,v in policies.items()}))
x['DVFS']=clocks
x['control']='Corrected T2816, original bridge and T2592 libm; no NZCV-spill candidate, semaphore changes, emitter C or diagnostic probe.'
x['candidate']='Only exclusive lift_fast_threadid bridge omits SIMD/FP; guards, tags, counter and original fallback preserved.'
p=x['metrics']['principal'];noise=max(p['modes'][v]['cv_percent'] for v in ['off','on']);gain=-p['median_delta_percent']
comparable=p['paired_95CI_percent'][1]<0 and gain>noise
x['conclusion']='OBSERVED_COMPARABLE_MAIN_CPU_GAIN' if comparable else 'NULL_OR_NOT_ABOVE_VARIATION'
x['acceptance_rule']=dict(paired_95CI_excludes_zero_in_improving_direction=p['paired_95CI_percent'][1]<0,median_gain_percent=gain,within_mode_max_CV_percent=noise,scope='Descriptive paired Thor result with observed DVFS; no causal frequency correction or Switch gain claim.')
x['optimization_accepted']=False;x['integration']='None; isolated pilot only, no NRO.'
(O/'evaluation.json').write_text(json.dumps(x,indent=2)+'\n')
assert run(['git','branch','--show-current']).strip()=='e1/t2825-threadid-pilot'
M.mkdir(parents=True,exist_ok=True)
for n in ['evaluation.json','build.json','closure.json','objects.json','candidate-closure.json','switch-candidate-closure.json','bridge-generated.receipt.json','bridge-generated-identity.json','switch-generated.receipt.json','switch-generated-identity.json','native-pilot.receipt.json','switch-pilot.receipt.json','switch-link-receipt.json','disk.json']:
 shutil.copyfile(O/n,M/n)
shutil.copyfile(O/'sentinels/receipt.json',M/'sentinels.json')
artifacts={}
for pth in O.rglob('*'):
 if pth.is_file() and pth.suffix in ['.json','.jsonl','.o','.elf','.S','.py','.log','.asm'] and pth.name not in ['identity.json','finalizer.json','final-remote.json'] and not any(pth.name.startswith(a) for a in ['adb','semantic-adb']):artifacts[pth.relative_to(O).as_posix()]=dict(sha256=sha(pth),bytes=pth.stat().st_size)
identity=dict(task='T2825',scope='PARTIAL_DIAGNOSTIC; inherited objects retained by hash, not newly accredited.',control_sha256=sha(R/'out/t2814/control/thor.elf'),candidate_sha256=sha(O/'on/thor.elf'),switch_reference_sha256=sha(R/'out/t2643/switch.elf'),switch_candidate_sha256=sha(O/'switch.elf'),artifacts=artifacts)
(O/'identity.json').write_text(json.dumps(identity,indent=2)+'\n');shutil.copyfile(O/'identity.json',M/'identity.json')
run(['git','add','scripts/t2825','metadata/tasks/T2825']);run(['git','commit','-m','runtime: close exclusive threadid pilot with eight Thor pairs (T2825)'])
C=run(['git','rev-parse','HEAD']).strip();run(['git','branch','entrega/2825-threadid-pilot',C]);run(['git','push','origin','e1/t2825-threadid-pilot','entrega/2825-threadid-pilot'])
remote=run(['git','ls-remote','--heads','origin','e1/t2825-threadid-pilot','entrega/2825-threadid-pilot']);assert len(remote.strip().splitlines())==2 and all(l.split()[0]==C for l in remote.strip().splitlines())
(O/'final-remote.json').write_text(json.dumps(dict(commit=C,remote=remote,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2)+'\n')
print(C,x['conclusion'],json.dumps({k:{a:v for a,v in m.items() if a not in ['modes','paired_percent']} for k,m in x['metrics'].items()}),flush=True)
