"""Close completed pairs with dispersion, observed DVFS, identities and verified publication."""
from pathlib import Path
import subprocess,sys,json,hashlib,datetime,statistics,re,shutil,time
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2847';M=W/'metadata/tasks/T2847';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def run(cmd):
 p=subprocess.run(list(map(str,cmd)),cwd=W,text=True,capture_output=True);assert p.returncode==0,(cmd,p.stdout[-1000:],p.stderr[-1500:]);return p.stdout
if '--wait' in sys.argv:
 while True:
  status=json.loads((O/'supervisor.json').read_text())
  if status['state']=='COMPLETE':break
  assert status['state']!='FAILED',status
  time.sleep(10)
assert json.loads((O/'supervisor.json').read_text())['state']=='COMPLETE'
assert run(['git','branch','--show-current']).strip()=='e1/t2847-immutable-rows'
for n in ['directed.json','composition.json','domain.json','reentry.json','publication.json','switch-domain.json']:assert json.loads((O/n).read_text())['status']=='PASS'
run([sys.executable,W/'scripts/t2847/evaluate.py',O]);x=json.loads((O/'evaluation.json').read_text());clocks=[]
for i in range(16):
 mode='on' if i%2 else 'off';d=O/f'pair-run-{i}-{mode}';policies={}
 for line in (d/'clocks.jsonl').read_text().splitlines():
  for policy,value in re.findall(r'CPU:/sys/devices/system/cpu/cpufreq/(policy\d+)\s+(\d+)',json.loads(line)['observed']):policies.setdefault(policy,[]).append(int(value))
 clocks.append(dict(run=i,mode=mode,policies={p:dict(median=statistics.median(v),min=min(v),max=max(v),samples=len(v),values=sorted(set(v))) for p,v in policies.items()}))
x.update(DVFS=clocks,control='Corrected T2816 with F4-V1+T2592 runtime and unchanged corpus; no semaphore/NZCV/emitter candidates.',candidate='Only immutable-row indirect cache in paired bridge and lookup; preemptive/quota and sampler guards unchanged.',integration='None; no NRO or integration merge.',correctness_scope='Directed full live state, guarded paths and recursive callbacks; all75320 lookup rows in actual466-object QEMU ELF. Guest gameplay runs on Thor; QEMU domain gate does not execute guest bodies.')
p=x['metrics']['principal'];noise=max(p['modes'][v]['cv_percent'] for v in ['off','on']);gain=-p['median_delta_percent'];x['conclusion']='OBSERVED_COMPARABLE_MAIN_CPU_GAIN' if p['paired_95CI_percent'][1]<0 and gain>noise else 'NULL_OR_NOT_ABOVE_VARIATION';x['acceptance_rule']=dict(paired_95CI_improves=p['paired_95CI_percent'][1]<0,median_gain_percent=gain,within_mode_max_CV_percent=noise,scope='Descriptive Thor DVFS result; no physical CP/GPU or Switch FPS claim.');(O/'evaluation.json').write_text(json.dumps(x,indent=2)+'\n')
disk=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_bytes={p:shutil.disk_usage(p+':/').free for p in ['C','V']},df=run(['wsl','-d','Ubuntu','--','df','-h','/']),vhdx_status='Not located by this task; no VHDX operations.');(O/'disk.json').write_text(json.dumps(disk,indent=2)+'\n');M.mkdir(parents=True,exist_ok=True)
for n in ['evaluation.json','build.json','composition.json','directed.json','reentry.json','publication.json','switch-domain.json','disk.json']:shutil.copyfile(O/n,M/n)
identity=dict(task='T2847',status='PARTIAL_DIAGNOSTIC',limits='Inherited runtime and corpus preserved by hash; no complete historical source/object accreditation.',binary={mode:dict(path=str(O/mode/'thor.elf'),sha256=sha(O/mode/'thor.elf')) for mode in ['off','on']},evidence={p.relative_to(O).as_posix():dict(sha256=sha(p),bytes=p.stat().st_size) for p in O.rglob('*') if p.is_file() and p.suffix in ['.json','.jsonl','.log','.o'] and p.name not in ['identity.json','final-remote.json'] and not p.name.startswith('adb')});(O/'identity.json').write_text(json.dumps(identity,indent=2)+'\n');shutil.copyfile(O/'identity.json',M/'identity.json')
run(['git','add','scripts/t2847','metadata/tasks/T2847']);run(['git','commit','-m','runtime: close immutable-row cache with eight Thor pairs (T2847)']);C=run(['git','rev-parse','HEAD']).strip();run(['git','branch','entrega/2847-immutable-rows',C]);run(['git','push','origin','e1/t2847-immutable-rows','entrega/2847-immutable-rows']);remote=run(['git','ls-remote','--heads','origin','e1/t2847-immutable-rows','entrega/2847-immutable-rows']);assert len(remote.strip().splitlines())==2 and all(l.split()[0]==C for l in remote.strip().splitlines());(O/'final-remote.json').write_text(json.dumps(dict(commit=C,remote=remote,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2)+'\n');print(C,x['conclusion'],json.dumps({k:{a:v for a,v in m.items() if a not in ['modes','paired_percent']} for k,m in x['metrics'].items()}),flush=True)
