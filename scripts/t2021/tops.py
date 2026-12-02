"""Per-TID top20 from CPU-clock sample periods, normalized inside each thread."""
from pathlib import Path
import re,json,sys
O=Path(sys.argv[1]);r=json.loads((O/'results.json').read_text());ids={int(k):v for k,v in r['identity'].items()};rows=[]
for line in (O/'perf-raw.txt').read_text().splitlines():
 m=re.match(r'\s*(\d+)\s+(\d+)\s+(\d+)\s+(.*)',line)
 if m:rows.append(dict(period_ns=int(m[1]),samples=int(m[2]),tid=int(m[3]),symbol=m[4]))
by={}
for role in ['main','draw-submit']:
 tid=next(tid for tid,x in ids.items() if x['role']==role);xs=[x for x in rows if x['tid']==tid];total=sum(x['period_ns'] for x in xs);assert total>0
 if role=='draw-submit':assert any(x['symbol']=='me1_gnm_dispatch' for x in xs),'drawing TID not corroborated'
 by[role]=dict(tid=tid,period_ns=total,samples=sum(x['samples'] for x in xs),top20=[dict(**x,percent_thread=100*x['period_ns']/total) for x in sorted(xs,key=lambda x:-x['period_ns'])[:20]])
(O/'top20.json').write_text(json.dumps(by,indent=2)+'\n');print(json.dumps({k:dict(tid=v['tid'],samples=v['samples'],first=v['top20'][0]) for k,v in by.items()},indent=2))
