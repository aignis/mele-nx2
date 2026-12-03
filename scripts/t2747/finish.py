"""Seal local correctness or completed measurement; publish only task files, no binaries."""
from pathlib import Path
import subprocess,sys,json,hashlib,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2747');read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
local='--local' in sys.argv
runs=read(O/'bank/runs.json');q=read(O/'bank/qemu.json');mut=read(O/'bank/mutants.json');assert len(runs)==6 and all(x['exit']==0 and x['result']['status']=='PASS' for x in runs);assert q['status']=='PASS';assert len(mut)==6 and all(x['killed_by_assertion'] for x in mut)
assert len({x['result']['semantic_digest'] for x in runs})==1
native=read(O/'native-objects.json')
for m in ['baseline','candidate']:
 t=read(O/(m+'.native.receipt.json'))['transformations'][0]
 for e in [t['script']]+t['inputs']:assert e.get('git_blob_sha256',e['sha256_before'])==e['sha256_before']==e['sha256_after'],e['local_path']
for row in native['rows']:assert sha(Path(row['object'].replace('/mnt/v/','V:/')))==row['sha256']
off=read(O/'off/receipt.json');on=read(O/'on/receipt.json');old=set(off['selected']);new=set(on['selected']);assert len(old-new)==len(new-old)==1
assert all(off['selected'][p]==on['selected'][p] for p in old&new);assert read(O/'baseline-equivalence.json')['status']=='PASS_IDENTICAL_INSTRUCTIONS_AND_RELOCATIONS'
sw=read(O/'switch/switch-objects.json');assert len(sw['objects'])==2
for x in sw['objects']:assert sha(Path(x['object'].replace('/mnt/v/','V:/')))==x['sha256']
paths=['bank/generation.json','bank/runs.json','bank/qemu.json','bank/mutants.json','native-objects.json','baseline.native.receipt.json','candidate.native.receipt.json','baseline-equivalence.json','off/receipt.json','on/receipt.json','off/probe-proof.json','on/probe-proof.json','switch/switch-objects.json']
r=dict(task='T2747',status='LOCAL_CORRECTNESS_PASS_THOR_QUEUED' if local else 'COMPLETE_8_PAIRS',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base_commit='3b45eac5f4ad5e00436fb2296fb6a3b77791cdc2',implementation='Only exact T2472 stable per-ID LiftCond broadcast delta; unchanged global sema_lock, timeout, token and priority algorithm; never destroy/reinitialize condition during ID reuse',correction=dict(native_sanitizers=['plain','ASan+UBSan','TSan'],oracle_cases=4320,semantic_digest=runs[0]['result']['semantic_digest'],mutants_killed=6,qemu_modes=2,scope='Directed T2477 production-body bank, pthread provider; WG disabled; no full game equivalence'),composition=dict(total_inputs=513,unchanged_inputs=len(old&new),changed=['lift_threads.o'],parity=False,emitter_C=False,baseline_disassembly='Exact instructions and relocations match retained accepted native object',historical_limits=native['limits']),artifacts={p:dict(path=str(O/p),sha256=sha(O/p)) for p in paths},optimization_accepted=False)
if not local:
 e=read(O/'evaluation.json');assert e['status']=='COMPLETE_8_PAIRS';r.update(summary=e['metrics'],evaluation_sha256=sha(O/'evaluation.json'),parity=read(O.parent/'t2737/final-remote.json'))
p=W/'metadata/tasks/T2747/receipt.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(r,indent=2)+'\n')
if not local:
 call=lambda args:subprocess.check_output(['git',*args],cwd=W,text=True)
 assert call(['branch','--show-current']).strip()=='e1/t2747-semaphore-id'
 subprocess.run(['git','add','metadata/tasks/T2747/receipt.json'],cwd=W,check=True);subprocess.run(['git','commit','-m','T2747 preserve completed independent eight-pair semaphore evaluation'],cwd=W,check=True)
 subprocess.run(['git','push','origin','HEAD:refs/heads/e1/t2747-semaphore-id','HEAD:refs/heads/entrega/2747-semaphore-id'],cwd=W,check=True)
 h=call(['rev-parse','HEAD']).strip();remote=call(['ls-remote','origin','refs/heads/e1/t2747-semaphore-id','refs/heads/entrega/2747-semaphore-id']);assert len(remote.splitlines())==2 and all(l.split()[0]==h for l in remote.splitlines());(O/'final-remote.json').write_text(json.dumps(dict(commit=h,remote=remote),indent=2))
print(r['status'],flush=True)
