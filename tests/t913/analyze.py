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
 ratio=m[1]['cpu_ms_per_flip']/m[0]['cpu_ms_per_flip'] if all(m) and m[0]['cpu_ms_per_flip'] else None
 interval_sids=set(records[0].get('selected_submit_ids',[]))|set(records[1].get('selected_submit_ids',[]))
 pairs.append(dict(pair=pi,strict=strict,different_submits=diffs,interval_different_submits=[x for x in diffs if x['submit'] in interval_sids],first_different_submit=diffs[0]['submit'] if diffs else None,cpu_second_first_ratio=ratio,
  metric_deltas={key:records[1]['metrics'][key]-records[0]['metrics'][key] for key in ['submits','draws','dispatches','dcb_bytes','ccb_bytes','main_progress_callbacks']} if all('metrics' in x for x in records) else None))
keys=['cpu_ms_per_flip','wall_seconds','flip_emitter_wall_seconds','observer_wall_seconds']
dispersion={key:describe([r['result']['measurement'].get(key) if r['result']['measurement'] else None for r in runs]) for key in keys}
for key in ['submits','draws','dispatches','dcb_bytes','ccb_bytes','main_progress_callbacks']:
 dispersion[key]=describe([r.get('metrics',{}).get(key) for r in runs])
report=dict(status='AA_DIAGNOSTIC_ONLY',protocol_sha256=sha(root/'protocol-t912.frozen'),equivalence_valid=False,cpu_gain_claim=False,
 runs=runs,pairs=pairs,dispersion=dispersion,pair_ratio_dispersion=describe([p['cpu_second_first_ratio'] for p in pairs]),
 limitations=['No posthoc thresholds or statistical acceptance decision.','Strict signatures include addresses embedded in commands and do not certify resource contents.',
 'Progress callbacks cover selected translated blocks, not every block.','HLE per logical thread/API absent; principal published HLE counters are asynchronous diagnostics.',
 'T909 is a static inventory: 37 MRS, 13 potentially covered and 24 excluded; no dynamic causality.'])
(root/'diagnosis.json').write_text(json.dumps(report,indent=2))
print(json.dumps(dict(status=report['status'],runs=len(runs),cpu=dispersion['cpu_ms_per_flip'],pairs=[dict(pair=p['pair'],strict=p['strict']['status'],different_submits=len(p['different_submits']),ratio=p['cpu_second_first_ratio']) for p in pairs]),indent=2))
