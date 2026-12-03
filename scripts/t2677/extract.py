"""Predeclared #833 windows. Input runs.json: labels -> {run_dir}.
Automatic persisted OVERLAY MARK anchor; 5s closing margin +30s wait +3x20s.
"""
import argparse,hashlib,json,re,statistics
from pathlib import Path

def marker_anchor(run_dir):
 events=set()
 for name in ('overlay.log','t8-telemetry.log','emergency.log'):
  f=Path(run_dir)/name
  if f.exists():
   events.update((int(n),int(ts)) for n,ts in re.findall(r'OVERLAY MARK tramo=(\d+) ts=(\d+)',f.read_text(errors='replace')))
 assert len(events)==1,'Expected one Marcar tramo event per run; absent/multiple markers invalidate automatic anchor'
 tramo,ns=events.pop()
 return dict(tramo=tramo,timestamp_ns=ns,tick_ms=ns//1000000,closing_margin_ms=5000)

def analyze(spec):
 p=Path(spec['run_dir']);file=p/'t8-telemetry.log';data=file.read_bytes();rows={};ids=set()
 for line in data.decode(errors='replace').splitlines():
  if 'SAMPLER seq=' not in line:continue
  f=dict(re.findall(r'(\w+)=([^ ]+)',line));f['sample_tick']=int(re.search(r' tick=(\d+) SAMPLER',line).group(1));ids.add((f['build'],f['run']));seq=int(f['seq'])
  if seq in rows:assert rows[seq]==f,'Conflicting duplicate'
  rows[seq]=f
 assert len(ids)==1,'Mixed runs'
 rows=sorted(rows.values(),key=lambda x:x['sample_tick']);windows=[];anchor=marker_anchor(p);t0=anchor['tick_ms']+5000;reasons=[]
 for w in range(3):
  lo=t0+30000+w*20000;hi=lo+20000;intervals=[];boundary=[];gaps=[]
  for a,b in zip(rows,rows[1:]):
   if a['sample_tick']<hi and b['sample_tick']>lo:
    if int(b['seq'])!=int(a['seq'])+1 or b['sample_tick']-a['sample_tick']>7000:
     gaps.append(dict(first_seq=int(a['seq']),last_seq=int(b['seq']),seconds=(b['sample_tick']-a['sample_tick'])/1000))
    if not(lo<=a['sample_tick']<b['sample_tick']<=hi):
     boundary.append(dict(first_seq=int(a['seq']),last_seq=int(b['seq']),start_tick=a['sample_tick'],end_tick=b['sample_tick'],overlap_seconds=max(0,min(hi,b['sample_tick'])-max(lo,a['sample_tick']))/1000))
   if not(lo<=a['sample_tick']<b['sample_tick']<=hi):continue
   frames=int(b['frames'])-int(a['frames']);dt=(b['sample_tick']-a['sample_tick'])/1000
   ok=frames>0 and int(b['seq'])==int(a['seq'])+1 and 0<dt<=7
   ok=ok and all(int(r[k])==v for r in (a,b) for k,v in [('clk_cpu_mhz',998),('clk_gpu_mhz',1007),('clk_emc_mhz',3200)])
   ok=ok and all(int(r.get(k,0))==0 for r in (a,b) for k in ('errno','snapshot_busy','snapshot_error','final'))
   if not ok:reasons.append(f'window{w+1}: invalid interval ending seq{b["seq"]}');continue
   intervals.append(dict(seq=int(b['seq']),frames=frames,seconds=dt,main_ms=int(b['cpu_main_ms']),cp_ms=int(b['cpu_cp_ms'])))
  frames=sum(i['frames'] for i in intervals);seconds=sum(i['seconds'] for i in intervals)
  touching=[(a,b) for a,b in zip(rows,rows[1:]) if a['sample_tick']<hi and b['sample_tick']>lo]
  if not touching or touching[0][0]['sample_tick']>lo or touching[-1][1]['sample_tick']<hi:
   reasons.append(f'window{w+1}: telemetry does not bracket both boundaries')
  if gaps:reasons.append(f'window{w+1}: sequence gap or cadence>7s including boundaries')
  cadence=[i['frames']/i['seconds'] for i in intervals]
  cv=statistics.stdev(cadence)/statistics.mean(cadence) if len(cadence)>1 else float('inf')
  if seconds<6:reasons.append(f'window{w+1}: complete-interval coverage {seconds:.3f}s <6s; boundary discards={len(boundary)}, sequence/time gaps={len(gaps)}')
  if cv>0.10:reasons.append(f'window{w+1}: cadence CV>10%')
  windows.append(dict(boundary_discarded=boundary,sequence_or_time_gaps=gaps,coverage_definition="Sum of valid full SAMPLER interval durations inside fixed window; boundary overlap is excluded, not missing telemetry",index=w+1,start_tick=lo,end_tick=hi,intervals=intervals,frames=frames,seconds=seconds,cadence_cv=cv if cv!=float('inf') else None,main_ms_frame=sum(i['main_ms'] for i in intervals)/frames if frames else None,cp_ms_frame=sum(i['cp_ms'] for i in intervals)/frames if frames else None))
 metrics={}
 for metric,key in [('main','main_ms'),('cp','cp_ms')]:
  values=[w[metric+'_ms_frame'] for w in windows];n=sum(w['frames'] for w in windows)
  metrics[metric]=dict(weighted_ms_frame=sum(i[key] for w in windows for i in w['intervals'])/n if n else None,range_ms_frame=max(values)-min(values) if all(v is not None for v in values) else None,sd_ms_frame=statistics.stdev(values) if all(v is not None for v in values) else None)
 logs='\n'.join(f.read_text(errors='replace') for f in p.glob('*.log'))
 enabled='GFX_DIAG enabled' in logs and logs.rfind('GFX_DIAG enabled')>logs.rfind('GFX_DIAG disabled')
 mode=spec.get('diagnostic','on')
 assert mode in ('on','off')
 if mode=='on' and not enabled:reasons.append('Diagnostic activation not evidenced')
 if mode=='off' and 'GFX_DIAG enabled' in logs:reasons.append('OFF control contains diagnostic activation')
 return dict(diagnostic_mode=mode,anchor=anchor,identity=list(ids)[0],sha256=hashlib.sha256(data).hexdigest(),windows=windows,metrics=metrics,eligible=not reasons,reasons=reasons,r3_counters=logs.count('R3_COUNTERS'),r3_objects=logs.count('R3_OBJECT'))

def compare(sessions):
 out={};base=sessions['v1']
 for label in ('t2592','r3'):
  if label not in sessions:continue
  candidate=sessions[label];out[label]={}
  for metric in ('main','cp'):
   a=base['metrics'][metric];b=candidate['metrics'][metric];valid=base['eligible'] and candidate['eligible'];delta=a['weighted_ms_frame']-b['weighted_ms_frame'] if a['weighted_ms_frame'] is not None and b['weighted_ms_frame'] is not None else None
   noise=max(a['range_ms_frame'] or 0,b['range_ms_frame'] or 0)
   sensitivities=[]
   for omit in range(3):
    def cost(s):
     ints=[i for w in s['windows'] if w['index']!=omit+1 for i in w['intervals']];n=sum(i['frames'] for i in ints)
     return sum(i[metric+'_ms'] for i in ints)/n if n else None
    x,y=cost(base),cost(candidate);sensitivities.append(x-y if x is not None and y is not None else None)
   out[label][metric]=dict(reduction_ms_frame=delta,internal_range_bound=noise,leave_one_window_out=sensitivities,above_internal_variation=bool(valid and delta is not None and delta>noise and all(d is not None and d>0 for d in sensitivities)),limits='Adjacent correlated windows; no independent repeat or rendered FPS claim')
 return out
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('anchors',type=Path);p.add_argument('output',type=Path);a=p.parse_args();spec=json.loads(a.anchors.read_text());sessions={k:analyze(spec[k]) for k in ('v1','t2592','r3')};a.output.write_text(json.dumps(dict(sessions=sessions,comparison=compare(sessions)),indent=2)+'\n');print('WROTE',a.output)
