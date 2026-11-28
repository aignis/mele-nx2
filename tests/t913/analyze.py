"""Descriptive A/A diagnostics; no equivalence or improvement acceptance."""
import argparse,json,sys,statistics,math,re,hashlib
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/t886'))
from equivalence import load,compare
p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path)
a=p.parse_args();root=a.root
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(root/'protocol-t912.frozen')==json.loads((root/'plan.json').read_text())['protocol_sha256']
def describe(values):
 values=[x for x in values if x is not None]
 if not values:return dict(n=0,missing=True)
 mean=statistics.mean(values);sd=statistics.stdev(values) if len(values)>1 else None
 return dict(n=len(values),min=min(values),max=max(values),mean=mean,median=statistics.median(values),sd=sd,cv=sd/mean if sd is not None and mean else None)
def case(path):
 if not (path/'result.json').exists():return dict(path=str(path),result=dict(status='NOT_RUN_OR_NO_RESULT',measurement=None,conflicts=[]),capture_error='No retained result; no values fabricated'),None
 result=json.loads((path/'result.json').read_text());bounds=json.loads((path/'boundaries.json').read_text())
 base=dict(path=str(path),result=result,hle_per_thread_api=dict(available=False,reason='No complete per-thread/API interval collector in this ELF; sampled role/log records are not call counts.'),
  resource_contents=dict(available=False,reason='T899 captures command buffers, not referenced resource contents.'))
 try:c=load(path)
 except (ValueError,OSError,KeyError,TypeError) as ex:
  base.update(capture_error=str(ex));return base,None
 manifest=json.loads((path/'capture.json').read_text())
 phase=False;window=[];sids=[]
 for ev in manifest['events']:
  if ev['kind']=='flip' and ev['id']==30:phase=True;continue
  if ev['kind']=='flip' and ev['id']==150:break
  if phase:window.append(ev)
 sids=[e['id'] for e in window if e['kind']=='submit']
 selected=[c['submits'][sid-1] for sid in sids]
 work=[w for ev in selected for w in ev['work']]
 dcb=sum(b['size'] for e in window if e['kind']=='submit' for b in e['buffers'] if b['lane']=='DCB')
 ccb=sum(b['size'] for e in window if e['kind']=='submit' for b in e['buffers'] if b['lane']=='CCB')
 blocks=None
 if all(str(f) in bounds for f in [30,150]):
  blocks=int(bounds['150']['progress']['blocks'])-int(bounds['30']['progress']['blocks'])
 metric=dict(submits=len(selected),draws=sum(w['kind'].startswith('draw') for w in work),
  dispatches=sum(w['kind']=='dispatch' for w in work),dcb_bytes=dcb,ccb_bytes=ccb,
  main_progress_callbacks=blocks,inputs=sum(e['kind']=='input' for e in window),
  dispatch_dimensions=dict(Counter('x'.join(map(str,w['groups'])) for w in work if w['kind']=='dispatch')),
  draw_work=[w for w in work if w['kind'].startswith('draw')])
 text=(path/'qemu.log').read_text();flips=json.loads((path/'flips.json').read_text())
 marker={x['id']:x for x in flips if x['id'] in [30,150]}
 base.update(metrics=metric,selected_submit_ids=sids,boundaries=bounds,
  scope='Ledger events strictly after flip30 marker and before flip150 marker; principal CPU/progress use independently emitted boundary checkpoints.',
  logged_hle_api_records=dict(counts=dict(Counter(re.findall(r'HOST_HLE_CALL ([^ ]+)',text))),coverage='Partial bounded logs over entire startup/run; no TID attribution, not HLE totals or interval counts.'),
  main_hle_diagnostic_delta=marker[150]['main_calls']-marker[30]['main_calls'] if set(marker)=={30,150} else None)
 return base,c
runs=[];pairs=[]
for pi in range(1,5):
 paths=[root/f'pair-{pi}'/str(i) for i in [1,2]]
 records=[];loaded=[]
 for path in paths:
  record,c=case(path);runs.append(record);records.append(record);loaded.append(c)
 strict=compare(*paths);diffs=[]
 if all(x is not None for x in loaded):
  left,right=loaded
  for sid in range(max(len(left['submits']),len(right['submits']))):
   x=left['submits'][sid] if sid<len(left['submits']) else None
   y=right['submits'][sid] if sid<len(right['submits']) else None
   if x!=y:diffs.append(dict(submit=sid+1,left=x,right=y))
 m=[r['result']['measurement'] for r in records]
 labels=['AB','BA','AB','BA'][pi-1]
 ratio=(m[1]['cpu_ms_per_flip']/m[0]['cpu_ms_per_flip'] if labels=='AB' else m[0]['cpu_ms_per_flip']/m[1]['cpu_ms_per_flip']) if all(m) and all(x['cpu_ms_per_flip']>0 for x in m) else None
 exclusions=[]
 external=root/f'pair-{pi}.external-conflicts.json'
 if external.exists():
  ext=json.loads(external.read_text());classify=root/f'pair-{pi}.external-classification.json'
  if classify.exists():
   classification=json.loads(classify.read_text());assert sha(external)==classification['raw_evidence_sha256'];ext=[x for x in ext if x['pid'] not in classification['confirmed_idle_daemon_pids']]
  if ext:exclusions.append(dict(reason='concurrency',evidence=str(external)))
 for ri,record in enumerate(records):
  res=record['result']
  if res['conflicts']:exclusions.append(dict(run=ri+1,reason='concurrency'))
  if res['status']!='MEASURED_PENDING_EQUIVALENCE':exclusions.append(dict(run=ri+1,reason='technical_run_failure',detail=res))
  if record.get('capture_error'):exclusions.append(dict(run=ri+1,reason='incomplete_capture'))
  if res['measurement'] and max(res['measurement']['boundary_latency_ms'])>10:exclusions.append(dict(run=ri+1,reason='boundary_observation_latency_over_10ms',latencies=res['measurement']['boundary_latency_ms']))
  command=json.loads((paths[ri]/'command.json').read_text()) if (paths[ri]/'command.json').exists() else []
  if not all(x in command for x in ['ME1_FAST_HLE=1','ME1_FAST_TIER2=0','T84_SEED=101']) or command[:3]!=['taskset','-c','0,1']:exclusions.append(dict(run=ri+1,reason='incorrect_config'))
  record['label']=labels[ri]
 interval_sids=set(records[0].get('selected_submit_ids',[]))|set(records[1].get('selected_submit_ids',[]))
 pairs.append(dict(pair=pi,order=labels,technical_exclusions=exclusions,excluded=bool(exclusions),strict=strict,different_submits=diffs,interval_different_submits=[x for x in diffs if x['submit'] in interval_sids],first_different_submit=diffs[0]['submit'] if diffs else None,cpu_B_over_A_ratio=ratio,
  metric_deltas={key:records[1]['metrics'][key]-records[0]['metrics'][key] for key in ['submits','draws','dispatches','dcb_bytes','ccb_bytes','main_progress_callbacks']} if all('metrics' in x for x in records) else None))
keys=['cpu_ms_per_flip','wall_seconds','flip_emitter_wall_seconds','observer_wall_seconds']
dispersion={key:describe([r['result']['measurement'].get(key) if r['result']['measurement'] else None for r in runs]) for key in keys}
for key in ['submits','draws','dispatches','dcb_bytes','ccb_bytes','main_progress_callbacks']:
 dispersion[key]=describe([r.get('metrics',{}).get(key) for r in runs])
ratios=[p['cpu_B_over_A_ratio'] for p in pairs if not p['excluded']]
complete=len(ratios)==4 and all(r is not None for r in ratios)
ci=None
if complete:
 logs=[math.log(x) for x in ratios];mean=statistics.mean(logs);margin=3.182*statistics.stdev(logs)/math.sqrt(4)
 ci=[math.exp(mean-margin),math.exp(mean+margin)]
stability=dict(batch_complete=complete,n_included=len(ratios),ci95=ci,t_critical=3.182,
 provisional_stable=bool(complete and ci[0]>=.90 and ci[1]<=1.10 and all(.85<=r<=1.15 for r in ratios)),
 semantic_equivalence=False,CPU_gain=False)
report=dict(stability=stability,status='AA_DIAGNOSTIC_ONLY',protocol_sha256=sha(root/'protocol-t912.frozen'),equivalence_valid=False,cpu_gain_claim=False,
 acquired_results=sum(r['result']['status']!='NOT_RUN_OR_NO_RESULT' for r in runs),runs=runs,pairs=pairs,dispersion=dispersion,pair_ratio_dispersion=describe([p['cpu_B_over_A_ratio'] for p in pairs]),
 limitations=['Timing stability uses T912 predeclared limits only and never certifies semantic equivalence.','Strict signatures include addresses embedded in commands and do not certify resource contents.',
 'Progress callbacks cover selected translated blocks, not every block.','HLE per logical thread/API absent; principal published HLE counters are asynchronous diagnostics.',
 'T909 is a static inventory: 37 MRS, 13 potentially covered and 24 excluded; no dynamic causality.'])
(root/'diagnosis.json').write_text(json.dumps(report,indent=2))
print(json.dumps(dict(status=report['status'],runs=len(runs),cpu=dispersion['cpu_ms_per_flip'],pairs=[dict(pair=p['pair'],strict=p['strict']['status'],different_submits=len(p['different_submits']),ratio=p['cpu_B_over_A_ratio']) for p in pairs]),indent=2))
