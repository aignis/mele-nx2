import json,re,hashlib
from pathlib import Path
out=Path('out/t3274');m=json.loads((out/'collection/manifest.sha256.json').read_text());assert m['complete'] and not m['archives']
for f in m['files']:
 p=Path(f['local']);assert p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
run=Path(m['files'][0]['local']).parent;nro=Path('out/t3264/T3264-OFF-ME1.nro').read_bytes();sha=hashlib.sha256(nro).hexdigest();build=nro[64:80].hex();assert sha=='92df15994906d3a939c3ea4fbbb4b57a7919f9cd1586b2e63cae67b8e746782f' and run.parent.name==build
session=(run/'session.partial').read_text();assert 'build='+build in session and 'run='+run.name in session
records=[json.loads(l) for l in (run/'off-autobench.jsonl').read_text().splitlines()];marks=[r for r in records if r.get('event')=='MARK'];assert len(marks)==1;mark=marks[0]['mark_ms'];samples=[]
for l in (run/'t8-telemetry.log').read_text().splitlines():
 if ' SAMPLER ' not in l:continue
 samples.append(dict(tick_ms=int(re.search(r' tick=(\d+)',l)[1]),seq=int(re.search(r' SAMPLER seq=(\d+)',l)[1]),final=int(re.search(r' final=(\d+)',l)[1])))
after=[s for s in samples if s['tick_ms']>=mark];overlay_marks=[l for l in (run/'overlay.log').read_text().splitlines() if 'OVERLAY MARK' in l];assert len(overlay_marks)==1
result=dict(task='T3274',status='VERIFIED_PARTIAL_TIMER_CAPTURE_NO_CLOSE',nro_sha256=sha,build=build,run=run.name,local_run=str(run.resolve()),files=m['file_count'],bytes=m['total_bytes'],all_local_hashes_verified=True,manifest='out/t3274/collection/manifest.sha256.json',mark=marks[0],overlay_marks=overlay_marks,total_sampler_records=len(samples),post_mark_samples=after,last_post_mark_elapsed_ms=after[-1]['tick_ms']-mark,post_mark_sample_span_ms=after[-1]['tick_ms']-after[0]['tick_ms'],DONE=any(r.get('event')=='DONE' for r in records),RUN_END='RUN_END' in session,final_sampler=any(s['final'] for s in samples),eligible_35_55_55_75_75_95_windows=0,archived=False,reason='No closure evidence; preserve remote run and all partials. Snapshot proves MARK/timer entry and six later SAMPLER records, not 100s completion or physical launcher return.',limits=['Full elapsed runtime before mark is not timed measurement','No claim that timer kept advancing/rendering beyond last persisted sample','Menu A prompt alone cannot establish timer or HUD behavior; record MARK is the evidence'])
(out/'receipt.json').write_text(json.dumps(result,indent=2));print('PASS partial snapshot',len(after),'post-mark samples',result['last_post_mark_elapsed_ms'],'ms; no archive')
