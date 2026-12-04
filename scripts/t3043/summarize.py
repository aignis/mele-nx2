"""Summarize complete contiguous per-swap Eden telemetry; never accept invalid CPU."""
import argparse,json,re
p=argparse.ArgumentParser();p.add_argument('log');p.add_argument('--first',type=int,default=1);p.add_argument('--last',type=int,required=True);a=p.parse_args()
rows={}
for line in open(a.log,encoding='utf-8',errors='replace'):
 m=re.search(r'\[eden\] frame=(\d+) cpu_valid=(true|false|1|0) hz=([\d.e+]+) phases_wall_cpu=(.*?) commands=([\d,]+)',line)
 if not m: continue
 n=int(m[1])
 if not a.first<=n<=a.last: continue
 if n in rows: raise SystemExit('duplicate frame')
 if m[2] not in ('true','1'): raise SystemExit('invalid CPU coverage')
 phases={int(k):(int(w),int(c)) for k,w,c in re.findall(r'(\d+):(\d+)/(\d+)',m[4])}
 if set(phases)!=set(range(16)): raise SystemExit('missing phases')
 hz=float(m[3]); commands=list(map(int,m[5].split(',')))
 if hz<=0 or len(commands)!=6: raise SystemExit('invalid units/counters')
 rows[n]={'wall_ms':sum(v[0] for v in phases.values())*1000/hz,'cpu_ms':sum(v[1] for v in phases.values())*1000/hz,'translation_cpu_ms':sum(v[1] for k,v in phases.items() if k not in (1,12,13,14,15))*1000/hz,'wait_cpu_ms':sum(phases[k][1] for k in (1,13))*1000/hz,'present_cpu_ms':phases[12][1]*1000/hz,'flush_cpu_ms':phases[14][1]*1000/hz,'report_cpu_ms':phases[15][1]*1000/hz,'commands':commands}
if a.first<1 or a.last<a.first or set(rows)!=set(range(a.first,a.last+1)): raise SystemExit('incomplete window (frame zero is partial)')
print(json.dumps({'first':a.first,'last':a.last,'frames':len(rows),'mean_ms':{k:sum(r[k] for r in rows.values())/len(rows) for k in next(iter(rows.values())) if k!='commands'},'commands':[sum(r['commands'][k] for r in rows.values()) for k in range(6)]},indent=2))
