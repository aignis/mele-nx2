"""Summarize preserved native evidence; does not launch or connect to Thor."""
from pathlib import Path
import json,hashlib,gzip,statistics,datetime,csv,subprocess,re
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2');O=R/'out/t2417';M=W/'metadata/tasks/T2417';M.mkdir(parents=True,exist_ok=True)
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def spread(a):return dict(n=len(a),mean=statistics.mean(a),sd=statistics.stdev(a) if len(a)>1 else None,min=min(a),max=max(a))
bank=read(O/'bank/native.json');bank_summary={}
for mode in ['F3_AF','relaxed','T2390']:
 d={str(active):spread([x['elapsed_ns'] for x in bank['rows'] if x['mode']==mode and x['witness']==active]) for active in [0,1]}
 d['on_delta_percent']=100*(d['1']['mean']/d['0']['mean']-1);bank_summary[mode]=d
logs=[(O/'bank/collected'/f"{x['mode']}-{x['repeat']}-{x['witness']}.log").read_text() for x in bank['rows']]
for key in ['wraps','padding','pressure']:assert all(int(re.search(key+r'=(\d+)',x)[1])>0 for x in logs)
variants={};rows=[]
for variant in ['clean','off','on','off-measured']:
 d=O/variant;x=read(d/'result.json');startup=read(d/'startup-proof.json')
 with gzip.open(d/'device/startup.log.gz','rt',errors='replace') as f:ring=[l.strip() for l in f if l.startswith(('RING_WITNESS','RING_INVARIANT_FAIL'))]
 records=[json.loads(l) for l in (d/'snapshots.jsonl').read_text().splitlines()] if (d/'snapshots.jsonl').exists() else []
 result=read(d/'results.json') if (d/'results.json').exists() else None
 actual_env=dict(re.findall(r'(ME1_[A-Z0-9_]+)=([^ ]+)',(d/'run.sh').read_text()))
 assert actual_env['ME1_NATIVE_THREADS']=='1'
 assert startup['originals_unchanged'] and startup['local_working_seed_unchanged']
 if result and variant in ['off','on','off-measured']:
  states=[r['ring_witness'] for r in records];assert all(st['enabled']==(variant=='on') for st in states)
  if variant=='on':assert states[-1]['calls']>states[0]['calls']>0
  else:assert all(st['calls']==0 for st in states)
 variants[variant]=dict(actual_environment=actual_env,attempt=x,startup=dict(returncode=startup['returncode'],stop_reason=startup['stop_reason'],originals_unchanged=startup['originals_unchanged'],local_working_seed_unchanged=startup['local_working_seed_unchanged'],pad_masks=startup['pad_masks'],fatal_lines=startup['fatal_lines']),ring_lines=ring,ring_samples=[dict(label=r['label'],state=r.get('ring_witness')) for r in records],summary=result['summary'] if result else None)
 rows.append(dict(phase='T2417 '+variant,status='MEASURED_EXPERIMENTAL' if result else 'STOPPED',summary=result['summary'] if result else None))
 if variant=='on':assert any('active=1' in l for l in ring)
 if variant in ['off','off-measured']:assert any('active=0' in l for l in ring)
 if variant=='clean':assert not ring
 for line in ring:
  if line.startswith('RING_INVARIANT_FAIL'):assert re.search(r'tid=\d+ owner=\d+ PC=0x[0-9a-f]+ W=0x[0-9a-f]+ R=0x[0-9a-f]+',line)
assert len({sha(O/v/'save-inventory.json') for v in variants})==1
assert variants['off']['attempt']['binary']==variants['on']['attempt']['binary']==variants['off-measured']['attempt']['binary']
assert variants['clean']['attempt']['binary']['sha256']!=variants['on']['attempt']['binary']['sha256']
deltas={}
for v,ref in [('off-measured','clean'),('on','clean'),('on','off-measured')]:
 a=variants[v]['summary'];b=variants[ref]['summary']
 deltas[v+'_versus_'+ref]=dict(submitflip_percent=100*(a['submitflip_s']['mean']/b['submitflip_s']['mean']-1),cpu_ms_frame_percent={k:100*(a['cpu_ms_frame'][k]['mean']/b['cpu_ms_frame'][k]['mean']-1) for k in a['cpu_ms_frame']}) if a and b else None
files={str(p.relative_to(O)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in O.rglob('*') if p.is_file() and p.name not in ['summary.json','table.csv'] and p.suffix!='.pyc'}
result=dict(task='T2417',status='EXPERIMENTAL_OBSERVER_INITIALIZATION_FALSE_POSITIVE' if any('RING_INVARIANT_FAIL' in l for v in variants.values() for l in v['ring_lines']) else 'EXPERIMENTAL_NATIVE_RESULTS',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),initial_game_failure={'kind':'OBSERVER_FALSE_POSITIVE_AT_INITIALIZATION','cause':'release_without_owner','guest_PC':'0x8f6ad8','evidence':'initial W and R setup precedes flag=0; first callback is event3 with calls=1, no reservation; does not establish a real producer overlap','source':'out/t2406/sources/code_174.s','source_sha256':sha(R/'out/t2406/sources/code_174.s')},base_commit='cc0bc0964f200a9d5183d2eb21c00b6e55f00a2a',input_commits={'T2401':'7cfc35fb','T2406':'fde3c203'},input_artifacts={str(p.relative_to(R)):sha(p) for p in [R/'out/t2401/build.json',R/'out/t2406/bank-results.json',R/'out/t2406/thor-manifest.json',R/'out/t2396-linux42/thor-manifest.json']},bank_status=bank['status'],bank_runs=len(bank['rows']),bank_cycles=len(bank['rows'])*1000,bank_cost_ns=bank_summary,native_negative=read(O/'negative/results.json'),variants=variants,deltas=deltas,evidence=files,limits=['Experimental: does not close4.2/4.3; corpus lacks outstanding I/O corrections','Synthetic bank observes projected protocol with lift_sync producer handoff, not guest payload semantics','Same restored save and CROSS-only load route; no movement or additional streaming claimed','Clean/OFF/ON are sequential windows in one session, not randomized repeated game trials','OFF retains hook call save/restore overhead; ON observer perturbs scheduling and cache','No NRO, SD or FTP; CPU bank is not Switch renderer performance','ON native game cost unavailable: observer aborts on initial flag clear before save load; no invariant safety acceptance','Initial OFF attempt stopped by measurement KeyError, not guest failure; off-measured is a separate preserved attempt','OFF ring symbol reads add three memory ranges at snapshot boundaries; observer duration preserved'])
(O/'summary.json').write_text(json.dumps(result,indent=2)+'\n');(M/'result.json').write_text(json.dumps(result,indent=2)+'\n')
historical=read(R/'out/t2398/comparison.json')['rows']
with (O/'table.csv').open('w',newline='') as f:
 c=csv.writer(f);c.writerow(['phase','status','SubmitFlip/s','sd','CPU main ms/frame','CPU draw ms/frame','CPU other ms/frame'])
 for row in historical+rows:
  s=row.get('summary') or row;s=s if isinstance(s,dict) else {};cpu=s.get('cpu_ms_frame',{});c.writerow([row['phase'],row['status'],s.get('submitflip_s',{}).get('mean'),s.get('submitflip_s',{}).get('sd'),*[cpu.get(g,{}).get('mean') for g in ['main','draw-submit','other']]])
print(result['status']);print(json.dumps(deltas,indent=2))
