"""Reduce all predeclared windows, no selection by measured costs."""
from pathlib import Path
import json,statistics,hashlib,datetime,csv,re
R=Path('V:/masseffect/me1-sw2');O=R/'out/t2819';W=Path(__file__).resolve().parents[2];M=W/'metadata/tasks/T2819';M.mkdir(parents=True,exist_ok=True)
read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def spread(v):
 return dict(n=len(v),mean=statistics.mean(v),min=min(v),max=max(v),sd=statistics.stdev(v) if len(v)>1 else None)
assert read(O/'supervisor.json')['state']=='COMPLETE'
legs=[]
for i,mode in enumerate(['off','on','off']):
 d=O/('run-a1-'+str(i)+'-'+mode);r=read(d/'results.json');assert len(r['windows'])==3
 snaps=[json.loads(l) for l in (d/'snapshots.jsonl').read_text().splitlines()]
 assert all(s['witness']['transform_hex']=='0058a2c56b002746d8ed0cc7000000000040000000000000' for s in snaps)
 clocks={}
 for line in (d/'clocks.jsonl').read_text().splitlines():
  for policy,value in re.findall(r'CPU:/sys/devices/system/cpu/cpufreq/(policy\d+)\n(\d+)',json.loads(line)['observed']):clocks.setdefault(policy,[]).append(int(value))
 legs.append(dict(leg=i,mode=mode,windows=r['windows'],summary=r['summary'],binary=read(d/'thor-manifest.json')['binary'],observed_frequency_khz={k:dict(min=min(v),median=statistics.median(v),max=max(v),samples=len(v)) for k,v in clocks.items()},clocks_sha256=sha(d/'clocks.jsonl'),snapshots_sha256=sha(d/'snapshots.jsonl')))
off=[w for leg in [legs[0],legs[2]] for w in leg['windows']];on=legs[1]['windows'];overhead={}
for role in ['main','draw-submit','other']:
 a=[w['cpu_ms_frame'][role] for w in off];b=[w['cpu_ms_frame'][role] for w in on]
 overhead[role]=dict(off=spread(a),on=spread(b),change_percent=100*(statistics.mean(b)/statistics.mean(a)-1),off_before_after_percent=100*(legs[2]['summary']['cpu_ms_frame'][role]['mean']/legs[0]['summary']['cpu_ms_frame'][role]['mean']-1),outside_off_range=min(b)>max(a) or max(b)<min(a))
d=O/'run-a1-1-on';snap=[json.loads(l) for l in (d/'route-snapshots.jsonl').read_text().splitlines()];assert len(snap)==6
handlers={};windows=[];routes=['fast','rejection','fallback']
for i,(a,b) in enumerate(zip(snap[::2],snap[1::2])):
 assert a['label']==f'window-{i+1}-start' and b['label']==f'window-{i+1}-end'
 assert a['t2819_overflow']==b['t2819_overflow']==0
 aa={r['key']:r for r in a['rows']};bb={r['key']:r for r in b['rows']};freq=b['t2819_frequency'];totals={k:dict(count=0,cpu_ns=0,wall_ns=0) for k in routes}
 for key,r in bb.items():
  old=aa.get(key,dict(count=[0]*3,cpu_ns=[0]*3,wall_ticks=[0]*3))
  for j,route in enumerate(routes):
   n=r['count'][j]-old['count'][j];cpu=r['cpu_ns'][j]-old['cpu_ns'][j];wall=(r['wall_ticks'][j]-old['wall_ticks'][j])*1e9/freq
   assert n>=0 and cpu>=0 and wall>=0
   h=handlers.setdefault((key,route),dict(site=key,name=r['name'] or '(unresolved)',route=route,windows=[]))
   h['windows'].append(dict(window=i+1,count=n,cpu_ns=cpu,wall_ns=wall,cpu_ns_call=cpu/n if n else None,cpu_ms_frame=cpu/1e6/on[i]['flips']))
   for k,v in [('count',n),('cpu_ns',cpu),('wall_ns',wall)]:totals[route][k]+=v
 completed=b['t2819_completed']-a['t2819_completed'];counted=sum(r['count'] for r in totals.values())
 windows.append(dict(window=i+1,counter_interval_seconds=b['host_monotonic']-a['host_monotonic'],performance_interval_seconds=on[i]['seconds'],counter_completed_delta=completed,sum_route_count=counted,non_atomic_count_difference=counted-completed,non_atomic_count_difference_percent=100*(counted/completed-1),routes=totals,flips=on[i]['flips']))
rank=[]
for h in handlers.values():
 n=sum(w['count'] for w in h['windows']);cpu=sum(w['cpu_ns'] for w in h['windows']);wall=sum(w['wall_ns'] for w in h['windows'])
 if n:rank.append(dict(**h,count=n,cpu_ns=cpu,wall_ns=wall,cpu_ns_call=cpu/n,wall_ns_call=wall/n,cpu_ms_frame=spread([w['cpu_ms_frame'] for w in h['windows']])))
rank.sort(key=lambda h:h['cpu_ns'],reverse=True)
result=dict(task='T2819',status='MEASURED_DIAGNOSTIC_ONLY',utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),base='T2592 accepted + T2816 corrected Thor math routing; original bridge in OFF',legs=legs,diagnostic_overhead=overhead,route_windows=windows,handlers=rank,limits=[
 'Inclusive CPU is CLOCK_THREAD_CPUTIME_ID between entry/exit probes. Includes saved-state probe and timing overhead; excludes the outer entry save and final exit restore, and counter aggregation. Not the uninstrumented per-handler cost.',
 'Wall counter includes sleeping, preemption and nested callbacks. Inclusive nested invocations can double-count; totals are not disjoint main-CPU attribution.',
 'Main native thread only. External dispatch is preserved and excluded; child native threads execute ABI-identical diagnostic calls but are not counted.',
 'Rejection = gate/table refusal before fast handler; fallback = fast handler returned tagged UINT64_MAX; fast = accepted fast return.',
 'Snapshots are read-only sequential non-atomic reads; counter intervals bracket performance snapshots and differ by their observer overhead. Completed calls only; boundary-spanning calls can include time outside window.',
 'Per-handler cpu_ms_frame uses the corresponding performance-window flips and is approximate because counter/performance boundaries differ; raw per-call CPU and counts remain the primary instrumented measurements.',
 'DVFS observed, not locked. OFF/ON/OFF reveals variation/drift but does not permit subtracting a universal per-call diagnostic cost.',
 'Observed policy7 median differs: OFF 1843200kHz versus ON 3187200kHz. ON/OFF CPU deltas are whole-experiment perturbations including DVFS, not a pure fixed-frequency probe tax. Clean uninstrumented per-handler attribution is unavailable from this experiment.',
 'Thor CPU bank, not Switch performance, GPU time or rendered FPS. No optimization or NRO. Inherited objects conserved by hash, source-object coverage partial.',
 'Initial failed pre-window attempt preserved in run-0-off; no completed measurement windows discarded. Reducer identity comes from first measured boundary; transient threads at stabilization-start are outside measured windows.'
 ],validation=read(O/'validation.json'),build=read(O/'build.json'))
(O/'evaluation.json').write_text(json.dumps(result,indent=2));(M/'result.json').write_text(json.dumps(result,indent=2))
with (M/'handlers.csv').open('w',newline='') as f:
 writer=csv.writer(f);writer.writerow(['site','name','route','count','inclusive_cpu_ns_call','inclusive_wall_ns_call','cpu_ms_frame_mean','cpu_ms_frame_min','cpu_ms_frame_max'])
 for h in rank:writer.writerow([h['site'],h['name'],h['route'],h['count'],h['cpu_ns_call'],h['wall_ns_call'],h['cpu_ms_frame']['mean'],h['cpu_ms_frame']['min'],h['cpu_ms_frame']['max']])
print(json.dumps(dict(overhead=overhead,top=[{k:h[k] for k in ['name','route','count','cpu_ns_call','cpu_ms_frame']} for h in rank[:8]],routes=windows),indent=2))
