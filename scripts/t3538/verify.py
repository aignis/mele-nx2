"""Semantic gate only; timings emitted by inherited fixture are not benchmark evidence."""
from pathlib import Path
import subprocess,os,json,hashlib,time
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3538'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
b=json.loads((O/'build.json').read_text());candidate=Path(b['binary']['path']);assert sha(candidate)==b['binary']['sha256']
f4=R/'out/t2981-v7/f4.elf';old=json.loads((R/'out/t2981-v7/receipt.json').read_text());assert sha(f4)==old['binaries']['f4']
# A missing out-of-line symbol confirms this variant actually changes codegen.
nm=subprocess.check_output(['/usr/lib/llvm-19/bin/llvm-nm','--defined-only',str(candidate)],text=True)
assert not any(line.rstrip().endswith(' candidate_budget') for line in nm.splitlines())
runs=[]
for mode,p in [('candidate',candidate),('f4',f4)]:
 start=time.time();r=subprocess.run(['qemu-aarch64-static','-cpu','max',str(p)],env={**os.environ,'ME1_TIMING_REPEATS':'1'},capture_output=True,text=True,timeout=600)
 (O/(mode+'-equivalence.log')).write_text(r.stdout+r.stderr)
 assert r.returncode==0,(mode,r.stderr[-1500:]);assert 'PASS cases=1152 callbacks=576' in r.stdout,r.stdout
 result=json.loads(r.stdout.splitlines()[0]);runs.append(dict(mode=mode,sha256=sha(p),rc=r.returncode,elapsed_s=time.time()-start,traversals=result['traversals'],checksum=result['checksum'],log_sha256=sha(O/(mode+'-equivalence.log'))))
 print('PASS',mode,'1152 states',flush=True)
assert runs[0]['checksum']==runs[1]['checksum']
r=dict(task='T3538',status='PASS_1152_DIRECT_F4_CPP_CONTEXT_MEMORY_CASES',build_receipt_sha256=sha(O/'build.json'),runs=runs,candidate_budget_out_of_line_symbol=False,scope='Existing tree bank all 64 initial flag patterns; full guest context and guest memory against instruction semantics, then matching direct native F4 checksum; missing PC rejection and zero quota included',limits=['Not timing evidence, no NRO or whole-game integration','Finite positive quotas/resume cases retain the exact generated budget semantics, but broad interior/quota matrix is inherited, not rerun by this tree gate'])
(O/'equivalence.json').write_text(json.dumps(r,indent=2));print(r['status'],flush=True)
