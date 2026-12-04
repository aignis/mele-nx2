"""Reduce all16 LTO windows, retain DVFS/identities and publish isolated result."""
from pathlib import Path
import subprocess,sys,json,statistics,re,hashlib,shutil,datetime
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2864';M=W/'metadata/tasks/T2864';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd):
 p=subprocess.run(list(map(str,cmd)),cwd=W,text=True,capture_output=True);assert p.returncode==0,(cmd,p.stdout[-1000:],p.stderr[-2000:]);return p.stdout
assert run(['git','branch','--show-current']).strip()=='e1/t2864-lto-pairs';assert json.loads((O/'supervisor.json').read_text())['state']=='COMPLETE'
run([sys.executable,W/'scripts/t2864/evaluate.py',O]);x=json.loads((O/'evaluation.json').read_text());clocks=[]
for i in range(16):
 mode='on' if i%2 else 'off';d=O/f'pair-run-{i}-{mode}';policies={}
 for line in (d/'clocks.jsonl').read_text().splitlines():
  for p,v in re.findall(r'CPU:/sys/devices/system/cpu/cpufreq/(policy\d+)\s+(\d+)',json.loads(line)['observed']):policies.setdefault(p,[]).append(int(v))
 clocks.append(dict(run=i,mode=mode,policies={p:dict(median=statistics.median(v),min=min(v),max=max(v),samples=len(v),values=sorted(set(v))) for p,v in policies.items()}))
x.update(DVFS=clocks,control='Exact original T2592 ELF from T2850 base receipt; not corrected T2816.',candidate='Exact T2850 LTO ELF4daacd2c; no immutable-row cache.',integration='None; no NRO; Switch ISA/runtime acceptance independent.',QEMU='T2862/59c1292e same normal/LTO objects:27200 contracts, eight identical digests.')
p=x['metrics']['principal'];noise=max(p['modes'][v]['cv_percent'] for v in ['off','on']);gain=-p['median_delta_percent'];x['conclusion']='OBSERVED_COMPARABLE_MAIN_CPU_GAIN' if p['paired_95CI_percent'][1]<0 and gain>noise else 'NULL_OR_NOT_ABOVE_VARIATION';x['acceptance_rule']=dict(median_gain_percent=gain,within_mode_max_CV_percent=noise,pairedCI_excludes_zero_in_improving_direction=p['paired_95CI_percent'][1]<0);(O/'evaluation.json').write_text(json.dumps(x,indent=2)+'\n')
(O/'disk.json').write_text(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),free_bytes={p:shutil.disk_usage(p+':/').free for p in ['C','V']}),indent=2));M.mkdir(parents=True,exist_ok=True)
for n in ['preparation.json','evaluation.json','disk.json']:shutil.copyfile(O/n,M/n)
identity=dict(task='T2864',scope='Inherited ELF objects by pinned receipt/hash; no new compilation or global provenance claim.',evidence={p.relative_to(O).as_posix():dict(sha256=sha(p),bytes=p.stat().st_size) for p in O.rglob('*') if p.is_file() and p.suffix in ['.json','.jsonl','.log','.py'] and p.name not in ['identity.json','final-remote.json'] and not p.name.startswith('adb')});(O/'identity.json').write_text(json.dumps(identity,indent=2)+'\n');shutil.copyfile(O/'identity.json',M/'identity.json')
run(['git','add','scripts/t2864','metadata/tasks/T2864']);run(['git','commit','-m','test: close isolated LTO with eight Thor pairs (T2864)']);C=run(['git','rev-parse','HEAD']).strip();run(['git','branch','entrega/2864-lto-pairs',C]);run(['git','push','origin','e1/t2864-lto-pairs','entrega/2864-lto-pairs']);remote=run(['git','ls-remote','--heads','origin','e1/t2864-lto-pairs','entrega/2864-lto-pairs']);assert len(remote.strip().splitlines())==2 and all(l.split()[0]==C for l in remote.strip().splitlines());(O/'final-remote.json').write_text(json.dumps(dict(commit=C,remote=remote),indent=2)+'\n');print(C,x['conclusion'],json.dumps({k:{a:v for a,v in m.items() if a not in ['modes','paired_percent']} for k,m in x['metrics'].items()}),flush=True)
