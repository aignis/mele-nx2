from pathlib import Path
import json, hashlib, struct, math, importlib.util, gzip, datetime
R=Path('V:/masseffect/me1-sw2'); G=R/'out/t2463-anchored-monitor/game'
D=Path(__file__).resolve().parents[1]/'metadata/tasks/T2464';D.mkdir(parents=True,exist_ok=True)
load=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=[json.loads(l) for l in (G/'active-snapshots.jsonl').read_text().splitlines()]
b=load(G/'movement-boundary.json'); measured=[]
for phase in ('left','neutral-after-left','right','neutral-after-right'):
 group=[r for r in rows if r['phase']==phase];measured+=group[-2:] if phase.startswith('neutral') else group
spec=importlib.util.spec_from_file_location('validator',R/'out/t2463-anchored-monitor/tools/t2462/monitor.py');m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
assert m.validate(measured,b)['status']=='PASS_ACTIVE_ROUTE'
xyz=lambda r:struct.unpack('<fff',bytes.fromhex(r['witness']['transform_hex'])[:12])
anchor=b;distances={};reads={}
for phase in m.PHASES:
 group=[r for r in measured if r['phase']==phase]
 distances[phase]=math.dist(xyz(anchor if phase in ('left','right') else group[0]),xyz(group[-1]))
 reads[phase]=sum(r['pad']['successful_reads'] for r in group)
 if phase=='neutral-after-left':anchor=group[-1]
run=load(G/'result.json');proof=load(G/'startup-proof.json')
assert run['failure'] is None and not proof['fatal_lines']
assert proof['binary_sha256']=='7dcd9c6a096dcbebb98b2ce6669204ad8941caff03d10ea7040b4e6216bf161d'
with gzip.open(G/'device/startup.log.gz','rt',errors='replace') as f:
 failures=[l.strip() for l in f if any(k in l for k in ('RING_INVARIANT_FAIL','T1935_FATAL','HOST_BLOCK_FAULT','Assertion failed','SIGABRT'))]
assert not failures,failures
assert proof['stop_reason']=='active_route_complete'
audio=[json.loads(l) for l in (G/'audio-totals.jsonl').read_text().splitlines()]
files=['movement-boundary.json','active-snapshots.jsonl','active-result.json','result.json','startup-proof.json','audio-totals.jsonl','device/startup.log.gz','device/active-pad.jsonl','launch-manifest.json','run.py','launch.py']
artifacts={str((G/p).relative_to(R)):sha(G/p) for p in files}
for p in [R/'out/t2463-anchored-monitor/tools/t2462/monitor.py',R/'out/t2463-anchored-monitor/tools/t2453/monitor.py',R/'out/t2463-anchored-monitor/capture.py']:
 artifacts[str(p.relative_to(R))]=sha(p)
result=dict(task='T2464',status='PASS_MOVEMENT_ONLY',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),elf_sha256=proof['binary_sha256'],pid=int(run['pid']),remote=run['remote'],pre_arm_boundary=b,distances=distances,consumed_reads=reads,snapshot_count=len(rows),frame_delta=rows[-1]['counters']['vo_flips']-b['counters']['vo_flips'],ring_callbacks_delta=rows[-1]['ring_calls']-rows[0]['ring_calls'],aborts=0,ring_enabled=True,stop_reason=proof['stop_reason'],controlled_SIGINT_not_clean_exit=True,audio=dict(concurrent_accredited=False,count_delta=audio[-1]['count']-audio[0]['count'],hits_delta=[y-x for x,y in zip(audio[0]['hits'],audio[-1]['hits'])],lost_before=audio[0]['lost'],lost_after=audio[-1]['lost']),coverage='Single Normandy restored pawn; left/neutral/right/neutral; HLE consumed input, typed reciprocal identity, displacement >=1 each direction, frames and active ring witness. No audio concurrency, performance, lifecycle or clean-exit claim.',artifacts=artifacts)
(D/'result.json').write_text(json.dumps(result,indent=2)+'\n')
for name in ['movement-boundary.json','active-snapshots.jsonl','active-result.json']:(D/name).write_bytes((G/name).read_bytes())
print(json.dumps({k:result[k] for k in ['status','distances','consumed_reads','frame_delta','ring_callbacks_delta','audio']},indent=2))

