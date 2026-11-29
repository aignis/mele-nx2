"""Seal existing diagnostic evidence; does not run a guest or profiler."""
import hashlib,json,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];W=Path('/mnt/v/masseffect/me1-sw2/out/t993')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,v):p.write_text(json.dumps(v,indent=2)+'\n')
a=json.loads((W/'analysis.json').read_text());rs={r['run']:r for r in a['profiles']}
pairs=[]
for an,bn in [('p01A','p01B'),('p02A','p02B')]:
 x,y=rs[an],rs[bn];pairs.append(dict(control=an,candidate=bn,main_CPU_ratio=y['cpu_seconds']/x['cpu_seconds'],process_CPU_ratio=y['process_cpu_seconds']/x['process_cpu_seconds'],blocks_ratio=y['blocks']/x['blocks'],global_fast_HLE_ratio=y['async_flip_counters']['fast']/x['async_flip_counters']['fast']))
conclusions=dict(task='T993',pairs=pairs,explanation=[
 'Object wake domains remove sampled sync_notify/broadcast and much worker synchronization CPU; principal synchronization samples fall from 44% to 2-3% using exclusive conservative categories.',
 'The same 120 submits now occur with 2.69/3.10 times as many principal blocks and 4.91/5.40 times as many global fast-HLE calls. These are surplus execution counts, not proof of extra useful game work.',
 'Principal __wrap_me1_diag_block inclusive samples rise from 18.6-20.5% to 43.9-44.2%. The unchanged observer executes gettid and guard per dispatch, so block growth amplifies diagnostic CPU even though its implementation is identical.',
 'Indirect dispatch inclusive samples rise from 15.8-18.4% to 45.8-46.4%. Confirmed spin-helper samples rise from 1 per control to 10/13 per candidate. Combined evidence is consistent with more polling/dispatch as unnecessary worker wakes and lock contention disappear under paced flips.',
 'Principal CPU rises 14.4%/20.9%; process CPU drops about 42%. Saving worker CPU and spending more principal CPU are simultaneous, not contradictory. Neither certifies equivalent work or transferable gain.',
 'Useful host paths, confirmed polling, synchronization and observer are attributed per TID/function in attribution.json. Assembly-unwound dispatch remains explicitly unresolved rather than calling it useful work or polling.'
 ],missing_precise_datum='To name the exact surplus polling loop/predicate rather than only its dispatch/observer consequences, need guest caller PC + fast-HLE target/result or polled address/value at those surplus principal dispatches between 30/150. Existing global fast counter and partial assembly callchains do not retain that association; no observer/runtime change was authorized or made.',no_alternative_implemented=True,limits=a['limits'],strict_signatures=a['strict_signatures'])
save(W/'conclusions.json',conclusions)
for name in rs:
 C=W/name
 save(C/'acquisition-sha256.json',{str(p.relative_to(C)):sha(p) for p in sorted(C.rglob('*')) if p.is_file() and p.name!='acquisition-sha256.json'})
identity=dict(control_sha256='0e7dca8415217dc57cbdb586d5305af8f49c4468a915880f23a08419eb747a29',candidate_sha256='38c17e9dbbeea11ff3e5856485a4541a0ba80e500396fe4eab777e48505c030f',observer_object_sha256=sha(Path('/home/icasula/e1-t976-thor-calibration/out/t976/capture.o')))
commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
receipt=dict(task='T993',status='COMPLETE_DIAGNOSTIC_ATTRIBUTION_WITH_PRECISE_LIMIT',commit=commit,branch='e1/t993-thor-attribution',identity=identity,profiles=4,functional_gates=4,samples=sum(r['samples_total'] for r in rs.values()),samples_lost=0,strict_signatures=a['strict_signatures'],runtime_changed=False,observer_changed=False,game_gain_claim=False,selection=False,NRO=False,pairs=pairs,conclusions_sha256=sha(W/'conclusions.json'),analysis_sha256=sha(W/'analysis.json'),scripts={str(p.relative_to(R)):sha(p) for p in sorted((R/'tests/t993').glob('*.py'))},acquisitions={n:sha(W/n/'acquisition-sha256.json') for n in rs},C_free_after=shutil.disk_usage('/mnt/c').free)
save(W/'receipt.json',receipt)
print(json.dumps(dict(commit=commit,pairs=pairs,signatures=a['strict_signatures'],samples=receipt['samples']),indent=2))
