import json,re,hashlib
from pathlib import Path
out=Path('out/t3284');m=json.loads((out/'collection/manifest.sha256.json').read_text());assert m['complete'] and len(m['archives'])==2 and all(x['complete'] for x in m['archives'])
for f in m['files']:
 p=Path(f['local']);assert p.stat().st_size==f['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==f['sha256']
old=json.loads(Path('out/t3274/collection/manifest.sha256.json').read_text());old_by_remote={f['remote']:f for f in old['files']};changed=[dict(remote=f['remote'],previous=old_by_remote[f['remote']]['sha256'],final=f['sha256']) for f in m['files'] if f['remote'] in old_by_remote and f['sha256']!=old_by_remote[f['remote']]['sha256']]
rows=[]
for run in sorted((out/'collection/65178eb6e6ade5d7d99832f2025fa575').iterdir()):
 if not run.is_dir():continue
 session=(run/'session.partial').read_text(errors='replace');assert 'build=65178eb6e6ade5d7d99832f2025fa575' in session and 'run='+run.name in session
 records=[json.loads(l) for l in (run/'off-autobench.jsonl').read_text().splitlines()] if (run/'off-autobench.jsonl').exists() else []
 marks=[x for x in records if x.get('event')=='MARK'];done=[x for x in records if x.get('event')=='DONE'];mark=marks[-1]['mark_ms'] if marks else None
 samples=[]
 for l in (run/'t8-telemetry.log').read_text(errors='replace').splitlines():
  if ' SAMPLER ' in l:samples.append(dict(tick_ms=int(re.search(r' tick=(\d+)',l)[1]),seq=int(re.search(r' SAMPLER seq=(\d+)',l)[1]),final=int(re.search(r' final=(\d+)',l)[1])))
 after=[x for x in samples if mark is not None and x['tick_ms']>=mark]
 evidence=[]
 for name in ('emergency.log','terminal.log','overlay.log','t8-fatal.log'):
  for l in (run/name).read_text(errors='replace').splitlines():
   if re.search(r'RUN_END|event=(?:exit|abort|fatal)|LIFT_\w*EXIT|phase=(?:exit|shutdown)|session\.end|runtime\.end|OFF:',l):evidence.append(dict(file=name,line=l[:700]))
 rows.append(dict(run=run.name,local_run=str(run.resolve()),mark_records=marks,DONE_records=done,post_mark_samples=after,last_post_mark_elapsed_ms=after[-1]['tick_ms']-mark if after else None,RUN_END='RUN_END' in session,final_sampler=any(x['final'] for x in samples),exit_evidence=evidence))
latest=max(rows,key=lambda x:x['mark_records'][-1]['mark_ms'] if x['mark_records'] else -1)
result=dict(task='T3284',nro_sha256='92df15994906d3a939c3ea4fbbb4b57a7919f9cd1586b2e63cae67b8e746782f',build='65178eb6e6ade5d7d99832f2025fa575',manifest='out/t3284/collection/manifest.sha256.json',file_count=m['file_count'],bytes=m['total_bytes'],all_hashes_verified=True,archives=m['archives'],prior_partial_preserved='out/t3274/collection',changed_previous_files=changed,latest_run_by_mark=latest['run'],runs=rows,closure_confirmation='User prueba hecha y juego cerrado via orchestrator T3284',limits=['DONE/RUN_END recorded independently; no inferred timer completion or exit cause from UI or user confirmation alone'])
(out/'receipt.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
