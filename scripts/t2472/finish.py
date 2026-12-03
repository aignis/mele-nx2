"""Verify final T2472 evidence and publish its small immutable receipt."""
from pathlib import Path
import hashlib,json,subprocess,shutil,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2472');M=W/'metadata/tasks/T2472';M.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
runs=read(O/'bank/runs.json');mut=read(O/'bank/mutants.json');perf=read(O/'bank/performance.json');objects=read(O/'switch-objects.json')
assert len(runs)==6 and all(x['compile_exit']==x['exit']==0 for x in runs)
assert len({x['result']['semantic_digest'] for x in runs})==1
assert len(mut)==6 and all(x['killed_by_assertion'] and not x['timeout'] for x in mut)
assert [x['result']['isolated_target_wake_requests'] for x in runs]==[8,1,8,1,8,1]
assert len(perf['rows'])==14 and all(x['grants']==4000 for x in perf['rows'])
receipts=[]
for row in objects['objects']:
 local=Path(row['object'].replace('/mnt/v/','V:/'));receipt=Path(row['receipt'].replace('/mnt/v/','V:/'));assert sha(local)==row['sha256'] and sha(receipt)==row['receipt_sha256']
 r=read(receipt);assert r['compile_returncode']==0
 assert all(x['git_blob_sha256']==x['sha256_before']==x['sha256_after'] for x in r['sources']+r['headers'])
 receipts.append(r)
assert read(O/'bank/generation.json')['sources']['candidate']['source_sha256']==receipts[1]['sources'][0]['git_blob_sha256']
assert {x['git_path']:x['git_blob_sha256'] for x in receipts[0]['headers']}=={x['git_path']:x['git_blob_sha256'] for x in receipts[1]['headers']}
assert hashlib.sha256((W/'runtime/switch/source/lift_threads.c').read_bytes().replace(b'\r\n',b'\n')).hexdigest()==receipts[1]['sources'][0]['git_blob_sha256']
# Confirm the production delta is precisely the stable-condition substitution.
base=subprocess.check_output(['git','show','756caf45:runtime/switch/source/lift_threads.c']).decode()
s=(W/'runtime/switch/source/lift_threads.c').read_text()
s=s.replace('static LiftCond thread_changed;','static LiftCond thread_changed,sema_changed;').replace('static int thread_cond_ready;','static int thread_cond_ready,sema_cond_ready;')
s=s.replace('/* Stable for process lifetime, guarded by sema_lock. Reusing an ID must not\n * reset its condition: an old terminal waiter may still be reacquiring. */\nstatic LiftCond sema_changed[SEMA_MAX];\nstatic int sema_cond_ready[SEMA_MAX];\n','')
s=s.replace('static void sema_wake_all(int id) { if(sema_cond_ready[id])lift_cond_broadcast(&sema_changed[id]); }','static void sema_wake_all(void) { if(sema_cond_ready)lift_cond_broadcast(&sema_changed); }').replace('sema_wake_all(id);','sema_wake_all();').replace('lift_cond_ensure(&sema_changed[id],&sema_cond_ready[id])','lift_cond_ensure(&sema_changed,&sema_cond_ready)')
assert s==base
names=['bank/runs.json','bank/mutants.json','bank/performance.json','bank/generation.json','bank/build-environment.json','switch-objects.json','baseline.o.receipt.json','candidate.o.receipt.json','switch-symbols.json']
for n in names:shutil.copy2(O/n,M/Path(n).name)
files={str(p.relative_to(O)):dict(sha256=sha(p),bytes=p.stat().st_size) for p in O.rglob('*') if p.is_file() and '-source' not in str(p.relative_to(O)) and p.name!='verification.json'}
v=dict(task='T2472',status='PASS_HOST_EQUIVALENCE_AND_SWITCH_OBJECTS',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),implementation_commit=objects['objects'][1]['commit'],base_commit=objects['objects'][0]['commit'],delta='Stable LiftCond[512]/ready[512], initialized under unchanged global sema_lock, retained across delete/reuse; broadcast within ID. No HLE/shim, result, priority, count, timeout or scheduling delta.',source_delta_exact=True,oracle_cases=4320,semantic_digest=runs[0]['result']['semantic_digest'],sanitizers=['plain','ASan+UBSan','TSan'],mutants_killed=6,isolated_eligible_sleepers=[8,1],performance=perf,objects=objects,symbols=read(O/'switch-symbols.json'),reproduction=['python3 scripts/t2472/generate.py','python3 scripts/t2472/run.py','python3 scripts/t2472/mutants.py','python3 scripts/t2472/perf.py','python3 scripts/t2472/build.py','python3 scripts/t2472/symbols.py','python scripts/t2472/finish.py'],origin='T1876 bank.c/provider.h/generator from a0282da4; extraction rebound to actual baseline/current production bodies, trace no-ops and WG disabled in host adapter.',coverage=['FIFO/priority/token conservation 4320 oracle cases','cancel/delete/reuse incl old terminal waiter delayed across new waiter completion','spurious wake predicate loop, native timeout races and scripted timeout writeback','80 rounds x 8 native waiters/objects; full 511-ID capacity','8 unrelated IDs: notification scope 8 to 1'],limits=['Host CPU gain applies only to this pthread provider/workload; no physical Switch speedup accepted','Host adapter does not certify libnx scheduling, rank/service ownership or trace/WG integration','Switch compile only: no QEMU, NRO, link, FTP or Thor; final integration gates belong to E2','Static storage grows 4088 bytes on trace-OFF Switch (512 conditions and readiness flags replacing one)','Current-source object receipts complete for this changed translation unit only; no global inherited provenance claim'],files=files)
(O/'verification.json').write_text(json.dumps(v,indent=2));(M/'verification.json').write_text(json.dumps(v,indent=2));print(v['status'],v['semantic_digest'],perf['cpu_delta_percent'])
