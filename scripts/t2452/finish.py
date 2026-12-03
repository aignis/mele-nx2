"""Summarize preserved paired attempts, including failed variants without inventing windows."""
from pathlib import Path
import json,hashlib,re,csv,datetime,argparse
W=Path(__file__).resolve().parents[2];R=Path('V:/masseffect/me1-sw2/out');parser=argparse.ArgumentParser();parser.add_argument('--output',default='t2438-thor2');args=parser.parse_args();O=R/args.output
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def env(p):
 line=next(x for x in (p/'run.sh').read_text().splitlines() if x.startswith('env -i '));return dict(re.findall(r'(ME1_[A-Z0-9_]+)=([^ ]+)',line))
a,b=[env(O/n) for n in ('control','candidate')];diff={k:[a.get(k),b.get(k)] for k in a.keys()|b.keys() if a.get(k)!=b.get(k)}
assert set(diff)<={'ME1_T1943_RUN_ROOT','ME1_T1948_RET_PC','ME1_T1957_SITES'} and a['ME1_NATIVE_THREADS']==b['ME1_NATIVE_THREADS']=='1'
assert sha(O/'control/save-inventory.json')==sha(O/'candidate/save-inventory.json')
rows=[];f0=None;previous=None
for phase,name in [('F0','t2021-f0'),('F1a','t2021-f1a'),('F1','t2049-f1'),('F2',None),('F3','t2310-f3-thor2'),('F3-AF historical','t2328-af-variant'),('F3-AF control',args.output+'/control'),('F4 measured T2396','t2398/candidate'),('F4 final T2438',args.output+'/candidate')]:
 if name is None:rows.append(dict(phase=phase,status='THOR2_NOT_APPLICABLE_RENDERER'));continue
 directory=R/name;p=directory/'results.json'
 if not p.exists():rows.append(dict(phase=phase,status='UNMEASURED',attempt=read(directory/'result.json') if (directory/'result.json').exists() else None));continue
 x=read(p);s=x['summary'];mean=s['submitflip_s']['mean']
 if f0 is None:f0=mean
 row=dict(phase=phase,status=x['status'],source=str(p),source_sha256=sha(p),**s,delta_F0_percent=100*(mean/f0-1),previous_phase=previous['phase'] if previous else None,delta_previous_percent=100*(mean/previous['submitflip_s']['mean']-1) if previous else None)
 rows.append(row);previous=row
pair={}
for name in ('control','candidate'):
 d=O/name;attempt=read(d/'result.json');proof=read(d/'startup-proof.json');assert proof['originals_unchanged'] and proof['local_working_seed_unchanged']
 if attempt['failure'] is None:
  assert not proof['fatal_lines'] and proof['stop_reason']=='semantic_stability_complete'
  records=[json.loads(line) for line in (d/'snapshots.jsonl').read_text().splitlines()];assert len(records)==8
  assert all(x['witness']['logical_map']=='MapNOR01' and x['witness']['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000' for x in records)
 pair[name]=dict(attempt=attempt,startup=proof,evidence={str(p.relative_to(d)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in d.rglob('*') if p.is_file()})
control=read(O/'control/results.json')['summary'] if (O/'control/results.json').exists() else None
candidate=read(O/'candidate/results.json')['summary'] if (O/'candidate/results.json').exists() else None
delta=100*(candidate['submitflip_s']['mean']/control['submitflip_s']['mean']-1) if control and candidate else None
result=dict(task='T2452',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),status='PAIRED_THOR2_MEASURED' if all(x['attempt']['failure'] is None for x in pair.values()) else 'EXPERIMENT_STOPPED_WITH_EVIDENCE',primary_comparison='fresh F3-AF control versus updated F4 candidate bound by preparation.json',delta_submitflip_percent=delta,cpu_ms_frame_delta_percent={g:100*(candidate['cpu_ms_frame'][g]['mean']/control['cpu_ms_frame'][g]['mean']-1) for g in ['main','draw-submit','other']} if control and candidate else None,environment_differences=diff,rows=rows,pair=pair,limits=['Stationary CPU measurement only; active stress T2450 is a separate gate; no Switch performance claim','Thor CPU bank is not physical Switch performance or rendered FPS','Historical rows are context; primary paired comparison uses fresh identical protocol','HLE/fast-HLE/lookup counters retired TLS unavailable/null, not zero','30s stabilization + 3x60s; same save/Normandy transform; boundary reads sequential'])
(O/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
with (O/'table.csv').open('w',newline='') as f:
 writer=csv.writer(f);writer.writerow(['phase','status','SubmitFlip/s mean','sd','CV%','delta F0%','delta previous%','CPU main ms/frame','CPU draw ms/frame','CPU other ms/frame','call counters/frame'])
 for row in rows:
  s=row.get('submitflip_s',{});c=row.get('cpu_ms_frame',{});writer.writerow([row['phase'],row['status'],s.get('mean'),s.get('sd'),s.get('cv_percent'),row.get('delta_F0_percent'),row.get('delta_previous_percent'),*[c.get(g,{}).get('mean') for g in ['main','draw-submit','other']],'unavailable (retired TLS)'])
print(result['status'],'SubmitFlip delta%',delta,'CPU deltas%',result['cpu_ms_frame_delta_percent'])

# Preserve every live TID and its CPU/frame dispersion independently of role grouping.
import statistics
thread_rows=[]
for side in ('control','candidate'):
 x=read(O/side/'results.json')
 for tid,identity in x['identity'].items():
  values=[win['threads'][tid]['cpu_ms_frame'] for win in x['windows']]
  thread_rows.append(dict(side=side,tid=tid,**identity,mean=statistics.mean(values),sd=statistics.stdev(values),windows=values))
with (O/'threads.csv').open('w',newline='') as f:
 writer=csv.DictWriter(f,fieldnames=['side','tid','role','guest_fn','slot','mean','sd','windows']);writer.writeheader();writer.writerows(thread_rows)
result['paired_windows']=[dict(window=i+1,submitflip_delta_percent=100*(b['submitflip_s']/a['submitflip_s']-1),cpu_ms_frame_delta_percent={g:100*(b['cpu_ms_frame'][g]/a['cpu_ms_frame'][g]-1) for g in a['cpu_ms_frame']}) for i,(a,b) in enumerate(zip(read(O/'control/results.json')['windows'],read(O/'candidate/results.json')['windows']))]
result['historical_reference_note']='Historical F0/F1a/F1/F3 and F3-AF are preserved with their own source hashes; regenerated corpus/runtime and sequential windows differ. Only fresh control/candidate are the paired final comparison. Delta_previous is contextual, not a causal optimization estimate.'
result['thread_rows']=thread_rows
(O/'comparison.json').write_text(json.dumps(result,indent=2)+'\n')
