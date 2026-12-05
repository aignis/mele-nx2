"""Read and hash original T3490 attempt only; never repair or synthesize records."""
from pathlib import Path
import hashlib,json,re
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3560';O.mkdir(exist_ok=True)
load=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
manifest=R/'out/t3555/manifest.sha256.json';delivery=R/'out/t3555/delivery.json';m=load(manifest);context=load(delivery);run=next(r for r in context['runs'] if r['task']=='T3490');D=Path(run['local']);verified=[]
for row in m['files']:
 p=R/row['local']
 if not p.is_relative_to(D):continue
 assert row['complete'] and row['verified'] and p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],str(p)
 verified.append(dict(name=p.name,bytes=p.stat().st_size,sha256=sha(p)))
assert len(verified)==21
nro=R/run['nro'];assert sha(nro)==run['nro_sha256']=='af2f789623005a4951752c05cb66d82a583bc5f001ee8337f4413cff2e65caee'
def lines(name):return (D/name).read_text(errors='replace').splitlines()
def witnesses(name,pattern):return [dict(line=i,text=l) for i,l in enumerate(lines(name),1) if re.search(pattern,l)]
off=[json.loads(l) for l in lines('off-autobench.jsonl')];assert len(off)==1 and off[0]['event']=='MARK' and off[0]['duration_ms']==100000
mark=witnesses('overlay.log',r'^OVERLAY MARK ');assert len(mark)==1
mark_ns=int(re.search(r'\bts=(\d+)',mark[0]['text'])[1]);assert mark_ns//1000000==off[0]['mark_ms']
terminal=[]
for i,l in enumerate(lines('terminal.log'),1):
 ns=re.search(r'\bns=(\d+)',l);event=re.search(r'\bevent=(\S+)',l)
 if ns and event:terminal.append(dict(line=i,ns=int(ns[1]),event=event[1]))
last=max(terminal,key=lambda t:t['ns']);span=(last['ns']-mark_ns)/1e9
assert 0<span<100
end=witnesses('session.partial',r'^RUN_END ')+witnesses('emergency.log',r'^RUN_END ')+witnesses('t8-telemetry.log',r'^RUN_END ');assert not end
present=[json.loads(l) for l in lines('present-waits.jsonl')];closed=[r for r in present if r.get('state')=='closed'];frames=[r for r in present if 'frame' in r];assert len(closed)==1 and closed[0]['frames']==len(frames)==457
scene=load(D/'scene-mark.json');assert scene['build']==run['build'] and scene['run']==run['run'] and scene['marker']['timestamp_ns']==mark_ns
assert context['cfg']['state']=='ABSENT'
samplers=witnesses('t8-telemetry.log',r'^SAMPLER ');finals=[r for r in samplers if re.search(r'\bfinal=1\b',r['text'])]
r=dict(task='T3560',decision='DISCARD_AS_COMPLETE_100S_PERFORMANCE_MEASUREMENT',identity=dict(build=run['build'],run=run['run'],nro_sha256=sha(nro)),manifest=dict(path=str(manifest),sha256=sha(manifest),verified_files=verified),context=dict(path=str(delivery),sha256=sha(delivery)),mark=dict(off_record=off[0],overlay=mark[0],timestamp_ns=mark_ns,agreement='floor(ns/1e6) equals OFF mark_ms'),duration=dict(required_ms=100000,deadline_ms=off[0]['mark_ms']+100000,last_persisted_terminal=last,observed_span_from_mark_s=span,shortfall_to_deadline_s=100-span,complete_interval_accredited=False,scope='Last persisted event bounds observed evidence, not actual death time or exact physical session duration'),hud=dict(photo='1796139362/100 S reported in T3555 context; not independently image-validated here',defect='T3554: overlay runtime_now uses epoch-based libounce clock_gettime, whereas MARK/OFF poll use native tick ms; HUD arithmetic is not the timer input',clock_fix='T3554/T3556 correct overlay runtime_now only; cannot retroactively complete this attempt'),done=dict(records=0,off_file_bytes=(D/'off-autobench.jsonl').stat().st_size),ack=dict(accredited=False,reason='No final OFF result/closure witness; per-draw revision acknowledgement is not individually serialized in these originals, so absence does not prove callback never ran'),exit=dict(run_end=False,physical_return_to_launcher=context['runs'][1]['test_finished_basis'],automatic_clean_exit_accredited=False,last_terminal_event=last['event'],cause='Not attributed here; crash diagnosis belongs to E2'),presentations=dict(closed_record=closed[0],records=len(frames),scope='Only present-waits trace closed; not OFF timer DONE, full acquisition closure, 100s interval or new guest frames'),sampler=dict(samples=len(samplers),final_samples=len(finals)),scene=dict(file='scene-mark.json',identity_valid=scene.get('identity_valid'),anchors_match=scene.get('memory_anchors_match'),config='absent per E4 verified collection; CP OFF is separate from OFF clock issue'),limits=['No complete performance interval or valid control/candidate comparison from this attempt.','Partial original evidence is retained for diagnosis, never extrapolate 457 publications to 100s.','The huge HUD counter is independently reproduced by T3554; it does not establish a real duration or closure defect.','Persisted evidence stops before deadline; truncation, later unrecorded execution and exact cause remain uncertain.','No tests repeated, NRO/source changed, FTP performed or new physical run requested.'])
(O/'verdict.json').write_text(json.dumps(r,indent=2));print(json.dumps(dict(decision=r['decision'],verified_files=len(verified),mark_ms=off[0]['mark_ms'],observed_span_s=span,deadline_ms=r['duration']['deadline_ms'],DONE=0,RUN_END=False,publications=len(frames),final_sampler_samples=len(finals))))
