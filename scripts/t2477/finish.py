"""Seal reference-only preparation; refuses any production delta."""
from pathlib import Path
import hashlib,json,subprocess,datetime,shutil
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2477');M=W/'metadata/tasks/T2477';M.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert not subprocess.check_output(['git','diff','1951b322','--','runtime'],text=True).strip()
runs=read(O/'bank/runs.json');mutants=read(O/'bank/mutants.json');gen=read(O/'bank/generation.json');recipe=read(O/'recipe.json');environment=read(O/'bank/build-environment.json')
assert len(runs)==6 and all(x['compile_exit']==x['exit']==0 for x in runs)
assert len({x['result']['semantic_digest'] for x in runs})==1
assert len(mutants)==6 and all(x['compile_exit']==0 and x['killed_by_assertion'] and not x['timeout'] for x in mutants)
assert [x['result']['isolated_target_wake_requests'] for x in runs]==[8,1,8,1,8,1]
assert recipe['status']=='PREPARED_NOT_APPLIED' and not recipe['production_writes']
for n in ['bank.c','provider.h']:
 assert hashlib.sha256((W/'scripts/t2477'/n).read_bytes().replace(b'\r\n',b'\n')).hexdigest()==sha(O/'bank'/n)==environment['source_sha256'][n]
 assert hashlib.sha256(subprocess.check_output(['git','show',gen['bank_commit']+':scripts/t2477/'+n])).hexdigest()==sha(O/'bank'/n)
for label,item in gen['references'].items():
 src=subprocess.check_output(['git','show',item['commit']+':runtime/switch/source/lift_threads.c']);assert hashlib.sha256(src).hexdigest()==item['source_sha256']
 assert sha(O/'bank'/(label+'.inc'))==item['extraction_sha256']==environment['source_sha256'][label+'.inc']
for n in ['bank/runs.json','bank/mutants.json','bank/generation.json','bank/build-environment.json','recipe.json']:
 shutil.copy2(O/n,M/Path(n).name)
files={str(p.relative_to(O)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in O.rglob('*') if p.is_file() and p.name!='verification.json'}
v=dict(task='T2477',status='PASS_EXPANDED_REFERENCES_PREPARATION_ONLY',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_commit=subprocess.check_output(['git','rev-parse','1951b322'],text=True).strip(),production_delta=False,new_object_lock_candidate=False,independent_delivery=True,bank_commit=gen['bank_commit'],semantic_digest=runs[0]['result']['semantic_digest'],oracle_cases=4320,reference_modes=gen['references'],sanitizers=['plain','ASan+UBSan','TSan'],mutants_killed=6,extensions=dict(concurrent_capacity=dict(rounds=3,threads=16,attempts_per_thread=40,live_unique_ids=511,exhausted_attempts=129,concurrent_deletion=True),delayed_reuse_results=['OK after signal','ECANCELED after cancel then delete','EACCES after delete'],cross_id=dict(B_grants=32,A_infinite_pending=True,unchanged_A_generation_and_tokens=True),diagnostic_churn=dict(threads=4,cycles_per_thread=300,snapshots='Concurrent reader checks nondecreasing generation and valid fields under current bank_object_lock'),broadcast=dict(waiters_per_id=4,infinite=True,terminal_modes=['signal4','cancel4','delete4'],bounded_completion_seconds=1),bounds=[-1,0,512,100000]),recipe_sha256=sha(O/'recipe.json'),integration_gate_at_preparation=recipe['integration_gate'],finding='LIFT_SYNC_CHECKS requires LIFO release. Normal path uses short registry scope then object; create/delete nested registry->object release object first. No unlocking registry while object remains on rank stack.',reproduction=['python3 scripts/t2477/generate.py','python3 scripts/t2477/run.py','python3 scripts/t2477/mutants.py','python3 scripts/t2477/prepare.py','python scripts/t2477/finish.py'],limits=recipe['limits']+['No new lock implementation, Switch compilation, CPU comparison, QEMU, Thor, NRO or FTP in this preparation.','Historical label candidate means existing T2472 reference, not a per-ID-lock candidate.','Wake-one mutation was initially schedule-sensitive in the inherited suite; new four-infinite-waiter test kills it without relying on selection order.'],files=files)
(O/'verification.json').write_text(json.dumps(v,indent=2));(M/'verification.json').write_text(json.dumps(v,indent=2));print(v['status'],v['semantic_digest'])
