import csv,json,re,sys,hashlib
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/t886'))
from equivalence import compare,load
out=ROOT/'out/t923';cases=[out/'off/1',out/'on/1'];records=[]
for case in cases:
 result=json.loads((case/'result.json').read_text());assert result['stop']=='SEALED150' and not result['conflicts']
 text=(case/'qemu.log').read_text();assert 'T84_MODE mode=passive' in text and 'T84_PERTURB' not in text
 checkpoints=[dict(tid=int(a),flip=int(b),blocks=int(c),pc=d) for a,b,c,d in re.findall(r'T886_MAIN_PROGRESS tid=(\d+) slot=-1 flip=(\d+) blocks=(\d+) checkpoint=(\S+)',text)]
 assert [c['flip'] for c in checkpoints]==[30,150] and all(c['tid']==result['measurement']['tid'] for c in checkpoints)
 capture=load(case);manifest=json.loads((case/'capture.json').read_text());active=False;sids=[]
 for e in manifest['events']:
  if e['kind']=='flip' and e['id']==30:active=True;continue
  if e['kind']=='flip' and e['id']==150:break
  if active and e['kind']=='submit':sids.append(e['id'])
 work=[w for sid in sids for w in capture['submits'][sid-1]['work']]
 records.append(dict(mode=case.parent.name,result=result,checkpoints=checkpoints,progress=checkpoints[1]['blocks']-checkpoints[0]['blocks'],draws=sum(w['kind'].startswith('draw') for w in work),dispatches=sum(w['kind']=='dispatch' for w in work),signature_sha256=hashlib.sha256(json.dumps(capture,sort_keys=True).encode()).hexdigest()))
lines=(cases[1]/'hle-counts.tsv').read_text().splitlines();header=dict(x.split('=') for x in lines[0].split());assert int(header['tid'])==records[1]['result']['measurement']['tid'];assert header['dropped']=='0'
rows=list(csv.DictReader(lines[1:],delimiter='\t'));totals=Counter();apis={}
for row in rows:
 for k,v in list(row.items()):
  if k not in ['identity','site','api']:row[k]=int(v);totals[k]+=int(v)
 dest=apis.setdefault(row['api'],Counter())
 for k in ['general','fast','fallback']:dest[k]+=row[k]
boundaries=re.findall(r'T923_BOUNDARY requested=(\d+) acknowledged=(\d+) tid=(\d+) rc=(-?\d+)',(cases[1]/'qemu.log').read_text());assert [(a,b,d) for a,b,c,d in boundaries]==[('30','30','0'),('150','150','0')];assert all(int(c)==int(header['tid']) for a,b,c,d in boundaries)
assert not (cases[0]/'hle-counts.tsv').exists()
builds=[json.loads((out/(x+'.json')).read_text()) for x in ['off','on']];assert builds[0]['binary_sha256']==builds[1]['binary_sha256']
report=dict(status='DIAGNOSTIC_ONLY',runs=records,strict=compare(*cases),hle=dict(identity=header,boundaries=boundaries,totals=dict(totals),apis={k:dict(v) for k,v in apis.items()},sites=rows),binary_sha256=builds[0]['binary_sha256'],overhead_attribution=False,limitations=['Principal observed checkpoint window, not instantaneous flip-owner cutoff.','GENERAL plus FAST are bridge route entries; fallback is an attempt, not an additional completed call.','Site zero can represent direct or nested service entry.','CPU difference cannot establish diagnostic overhead when strict work differs.'])
(out/'diagnosis.json').write_text(json.dumps(report,indent=2))
print(json.dumps(dict(cpu=[r['result']['measurement']['cpu_ms_per_flip'] for r in records],strict=report['strict']['status'],totals=dict(totals),apis=report['hle']['apis']),indent=2))
