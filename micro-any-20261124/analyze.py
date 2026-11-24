from pathlib import Path
import csv,collections,json,hashlib
p=Path(__file__).resolve().parent;summary=[]
for d in sorted(p.glob('final-*-sentinel-*')):
 rows=list(csv.DictReader((d/'lanes.tsv').open(),delimiter='\t'));groups=collections.defaultdict(list)
 for r in rows:groups[(int(r['repeat']),int(r['positive_lane']))].append({k:int(v) for k,v in r.items()})
 cases=[]
 for (rep,pos),rr in groups.items():
  expected=int(any(r['input']>0 for r in rr));bylane={r['lane']:r for r in rr};assert len(rr)==64
  slots=[bylane[k]['slot_value'] for k in range(8)];assert all(r['slot_value']==slots[r['lane']%8] for r in rr)
  assert all(r['subgroup_lane']==r['lane']%8 for r in rr)
  assert all(r['publication_byte_offset']==(r['lane']//32)*4 for r in rr)
  assert all(r['published_value']==int(pos>=0 and r['lane']//8==pos//8) for r in rr)
  cases.append(dict(repeat=rep,positive_lane=pos,positive_subgroup=pos//8 if pos>=0 else None,cpu_or=expected,gpu_results=sorted(set(r['result'] for r in rr)),wrong_lanes=sum(r['result']!=expected for r in rr),slots=slots,subgroup_lane_ids=sorted(set(r['subgroup_lane'] for r in rr))))
 for rep in [1,2]:
  for i in range(65):
   a=[x for x in cases if x['repeat']==rep][i];b=[x for x in cases if x['repeat']==0][i];assert a['gpu_results']==b['gpu_results'] and a['slots']==b['slots']
 (d/'comparison.json').write_text(json.dumps(cases,indent=2));r=dict(run=d.name,cases=len(cases),failing_cases=sum(x['wrong_lanes']>0 for x in cases),wrong_lane_results=sum(x['wrong_lanes'] for x in cases),negative_case=cases[0],positive_positions_failing=[x['positive_lane'] for x in cases if x['repeat']==0 and x['wrong_lanes']],repeat_identical=True,effective_subgroup_observed=8);summary.append(r)
(p/'summary.json').write_text(json.dumps(summary,indent=2))
print([(r['run'],r['failing_cases']) for r in summary])
