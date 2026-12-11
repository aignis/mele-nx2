"""E1 original lifecycle-negative rows plus explicit wait-loss injection."""
import importlib.util,json,hashlib
from pathlib import Path
p=Path(__file__).parents[1]/'t3191/read.py';s=importlib.util.spec_from_file_location('adapter',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3193';O.mkdir(exist_ok=True)
spec=R/'out/t3187/result.json';trace=Path(json.loads(spec.read_text())['trace']);original=m.read(trace)
assert original['frames'][0]['coverage']==dict(main=True,waits=True,threads=True,thread_scope='observed game registry only; unregistered threads not accredited')
missing=R/'out/t3187/missing_exit.jsonl';r=m.read(missing);f=r['frames'][1]
assert f['coverage']['main'] and f['main_cpu_ns']==10 and f['coverage']['waits'] and not f['coverage']['threads']
assert f['total_thread_cpu_ns'] is None and f['known_thread_cpu_ns']==25
assert f['unknown_threads'] and any(t['cpu_ns'] is None for t in f['thread_cpu'])
assert f['unattributed_nonexecuting_ns']==7
raw=[json.loads(l) for l in trace.read_text().splitlines()];raw[-1]['loss']=1
lost=O/'injected-wait-loss.jsonl';lost.write_text(''.join(json.dumps(r)+'\n' for r in raw));q=m.read(lost)
for i in (0,1):
 f=q['frames'][i];assert f['main_cpu_ns']==10 and f['wall_ns']==50
 assert f['wait_nonexecuting_ns'] is None and f['unattributed_nonexecuting_ns']==40
 assert f['coverage']['main'] and not f['coverage']['waits'] and f['total_thread_cpu_ns'] is None
# Local per-cut wait error also invalidates its breakdown without erasing CPU.
raw=[json.loads(l) for l in trace.read_text().splitlines()];next(r for r in raw if r['kind']=='cut' and r['cut']==1)['errors']=1
bad=O/'injected-wait-error.jsonl';bad.write_text(''.join(json.dumps(r)+'\n' for r in raw));w=m.read(bad)
assert w['frames'][0]['main_cpu_ns']==10 and w['frames'][0]['unattributed_nonexecuting_ns']==40 and w['frames'][0]['wait_nonexecuting_ns'] is None
result=dict(task='T3193',status='PASS_ORIGINAL_MISSING_EXIT_AND_INJECTED_WAIT_LOSS',original_sha256=hashlib.sha256(trace.read_bytes()).hexdigest(),missing_exit_sha256=hashlib.sha256(missing.read_bytes()).hexdigest(),cases=dict(missing_exit=r,wait_loss=q,wait_error=w),limits='Missing-exit rows supplied by E1; wait loss/error injected explicitly into original E1 rows. CPU totals for unknown threads stay null; known sums are partial observations.')
(O/'result.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS missing thread: known25ns,totalnull; wait loss: main10ns retained, waitnull, rest40ns')

