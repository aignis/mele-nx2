"""Classify sampled CPU PCs and bound sampled user CPU ms/flip; never infer blocked time."""
from pathlib import Path
import json,re,sys
R=Path(sys.argv[1]);O=Path(sys.argv[2]);O.mkdir(exist_ok=True)
def category(s):
 if s.startswith(('_fn_','L_fn_','L_tso_')):return 'traducida','generated guest instruction block or ordering label'
 if 'pthread_mutex' in s or s=='lift_spin_yield_asm':return 'espera','synchronization/yield implementation sampled while ON CPU, not time blocked'
 if s in ['hle_dispatch_body','dispatch','me1_math_dispatch_frame']:return 'HLE','provider dispatch / emulated service'
 return 'runtime','bridge, diagnostics, selection, atomics or native libc support; caller attribution unavailable'
allr={}
for v in ['f0','f1a']+(['f1'] if (R/'out/t2049-f1/results.json').exists() else []):
 o=R/(f'out/t2021-{v}' if v!='f1' else 'out/t2049-f1');r=json.loads((o/'results.json').read_text());tops=json.loads((o/'top20.json').read_text());records={x['label']:x for x in map(json.loads,(o/'snapshots.jsonl').read_text().splitlines())};lo=records['window-3-end']['counters']['vo_flips']-records['window-1-start']['counters']['vo_flips'];hi=records['unsampled-start']['counters']['vo_flips']-records['stabilization-end']['counters']['vo_flips'];assert 0<lo<=hi
 rows=[]
 for l in (o/'perf-raw.txt').read_text().splitlines():
  m=re.match(r'\s*(\d+)\s+(\d+)\s+(\d+)\s+(.*)',l)
  if m:rows.append(dict(ns=int(m[1]),samples=int(m[2]),tid=int(m[3]),symbol=m[4]))
 result=dict(costs={},top20={},frame_bounds=dict(min=lo,max=hi,explanation='three windows enclosed by185s profile; profile enclosed by stabilization-end and unsampled-start; no exact counter at perf start/end'))
 for role,g in tops.items():
  result['top20'][role]=[dict(**x,category=category(x['symbol'])[0],basis=category(x['symbol'])[1]) for x in g['top20']]
  result['costs'][role]={}
  for name,match in [('service_lock',lambda s:s.startswith('service_lock')),('CAS',lambda s:'__aarch64_cas' in s)]:
   ns=sum(x['ns'] for x in rows if x['tid']==g['tid'] and match(x['symbol']));percent=100*ns/g['period_ns'];estimated_flips=185*r['summary']['submitflip_s']['mean']
   result['costs'][role][name]=dict(percent_user_cpu=percent,estimated_sampled_cpu_ms_frame=ns/1e6/estimated_flips,sampled_cpu_ms_frame_bounds=[ns/1e6/hi,ns/1e6/lo],sampled_period_ns=ns,estimator='sample period / (185s * mean three-window SubmitFlip rate); user CPU only, not wall or blocked time; frame alignment bound provided')
 allr[v]=result
if 'f1' not in allr:allr['f1']=dict(state='WAIT_VALID_E2_PACKAGE',costs=None)
(O/'profiles.json').write_text(json.dumps(allr,indent=2)+'\n');print('CLASSIFIED:',sum(len(v) for x in allr.values() for v in x.get('top20',{}).values()),'PCs; user CPU estimates and conservative frame bounds')
