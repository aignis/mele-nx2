"""Offline exact-ELF import attribution, count conservation and sampled CPU limits."""
from pathlib import Path
import json,struct,hashlib,csv,re,statistics,collections,shlex
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3081';M=O/'measured';C=O/'control';read=lambda p:json.loads(Path(p).read_text());sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ns={l.split()[-1]:int(l.split()[0],16) for l in (M/'native-symbols.txt').read_text().splitlines() if len(l.split())==3};b=(M/'thor.elf').read_bytes();off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
segments=[struct.unpack_from('<IIQQQQQQ',b,off+i*ent) for i in range(n)]
def memory(a,n):
 for typ,fl,p,v,pa,fs,ms,al in segments:
  if typ==1 and v<=a and a+n<=v+fs:return b[p+a-v:p+a-v+n]
 raise ValueError(hex(a))
def string(a):return memory(a,1) and b'' if not a else memory(a,200).split(b'\0')[0].decode()
count=struct.unpack('<Q',memory(ns['me1_import_map_count'],8))[0];imports={}
for i in range(count):
 site,slot,sym,binding,nid,name,resolved,shim=struct.unpack('<QQIIQQQQ',memory(ns['me1_import_map']+i*56,56));imports[site]=dict(import_name=string(resolved) if resolved else string(name),emitted_shim=string(shim) if shim else None,symbol=sym)
def target(a):
 if not a:return 'generic fallback: host_shim_hit resolves site'
 names=[k for k,v in ns.items() if v==a];return next((k for k in names if k.startswith('lift_fast_')),names[0] if names else hex(a))
def counters(p):
 d=p.read_bytes();assert len(d)%(16+512*48)==0;result={}
 for off in range(0,len(d),16+512*48):
  tid,overflow=struct.unpack_from('<QQ',d,off);assert not overflow,(tid,overflow)
  for j in range(512):
   site,t,e,done,mx,route,_=struct.unpack_from('<QQQQQII',d,off+16+j*48)
   if route:result[tid,site,t,route]=(e,done,mx)
 return result
allrows=[];windows=[];cap=read(M/'capture.json');main=cap['windows'][0]['tid']
for i in range(1,4):
 a=counters(M/f'count-{i}-begin.bin');z=counters(M/f'count-{i}-end.bin');rows=[]
 for key,end in z.items():
  start=a.get(key,(0,0,0));delta=[y-x for x,y in zip(start,end)];assert min(delta)>=0
  if not any(delta):continue
  tid,site,t,route=key;imp=imports.get(site,dict(import_name='UNRESOLVED_SITE',emitted_shim=None))
  row=dict(window=i,tid=tid,site=hex(site),target=hex(t),destination=target(t),route='fast' if route==1 else 'generic',entries=delta[0],returns=delta[1],uint64_max=delta[2],balance=delta[0]-delta[1],**imp);assert row['uint64_max']<=row['returns'];rows.append(row)
 allrows+=rows;windows.append(dict(window=i,entries=sum(r['entries'] for r in rows),returns=sum(r['returns'] for r in rows),balance=sum(r['balance'] for r in rows),main_entries=sum(r['entries'] for r in rows if r['tid']==main),threads=sorted({r['tid'] for r in rows})))
with (O/'counts-by-thread-import.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(allrows[0]));w.writeheader();w.writerows(allrows)
agg=collections.defaultdict(lambda:[0,0,0])
for r in allrows:
 if r['tid']==main:
  v=agg[r['import_name'],r['destination'],r['route']]
  for i,k in enumerate(['entries','returns','uint64_max']):v[i]+=r[k]
top=[dict(import_name=k[0],destination=k[1],route=k[2],entries=v[0],returns=v[1],uint64_max=v[2]) for k,v in sorted(agg.items(),key=lambda kv:-kv[1][0])]
with (O/'main-destinations.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(top[0]));w.writeheader();w.writerows(top)
def runtime(snapshot,tid):
 block=snapshot['threads'].split('TID '+str(tid)+'\n')[1].split('TID ')[0];lines=block.splitlines();return int(lines[1].split()[0])
def core(snapshot,tid):
 text=snapshot['threads'].split('TID '+str(tid)+'\n')[1].splitlines()[0];return int(text.rsplit(')',1)[1].split()[36])
def metrics(root):
 cap=read(root/'capture.json');result=[]
 for w in cap['windows']:
  a,z=w['begin'],w['end'];flips=z['counters']['vo_flips']-a['counters']['vo_flips'];cpu=runtime(z,w['tid'])-runtime(a,w['tid']);wall=z['host_monotonic']-a['host_monotonic'];result.append(dict(window=w['window'],cpu_ms_per_flip=cpu/flips/1e6,wall_ms_per_flip=wall/flips*1000,flips=flips,cpu_seconds=cpu/1e9,begin_core=core(a,w['tid']),end_core=core(z,w['tid'])))
 return result
control=metrics(C);measured=metrics(M);delta=100*(statistics.median(r['cpu_ms_per_flip'] for r in measured)/statistics.median(r['cpu_ms_per_flip'] for r in control)-1)
samples=collections.Counter();totals=[]
for i in range(1,4):
 total=0
 for row in csv.reader((M/f'window-{i}.csv').read_text().splitlines()):
  try:c=int(row[1]);tid=int(row[2])
  except (ValueError,IndexError):continue
  assert tid==main;samples[row[4].strip()]+=c;total+=c
 totals.append(total)
control_samples=collections.Counter()
for i in range(1,4):
 for row in csv.reader((C/f'window-{i}.csv').read_text().splitlines()):
  try:c=int(row[1]);int(row[2])
  except (ValueError,IndexError):continue
  control_samples[row[4].strip()]+=c
def env(root):
 line=next(l for l in (root/'run.sh').read_text().splitlines() if 'env -i PATH=' in l);tokens=shlex.split(line[line.index('env -i PATH='):]);return dict(t.split('=',1) for t in tokens[2:] if '=' in t and not t.startswith('>'))
aenv,zenv=env(C),env(M);envdiff={k:[aenv.get(k),zenv.get(k)] for k in aenv.keys()|zenv.keys() if aenv.get(k)!=zenv.get(k)}
assert set(envdiff)<={'ME1_T1943_RUN_ROOT','ME1_T1948_RET_PC','ME1_T1957_SITES'},envdiff
clocks={mode:[dict(window=w['window'],begin=w['clocks_begin'],end=w['clocks_end']) for w in read(root/'capture.json')['windows']] for mode,root in [('control',C),('measured',M)]}
fast_max_by_import=collections.Counter()
for r in allrows:
 if r['route']=='fast':fast_max_by_import[r['import_name']]+=r['uint64_max']
fallback_entries=sum(r['entries'] for r in allrows if r['route']=='generic' and r['target']=='0x0')
receipt=dict(task='T3081',status='MEASURED_THREE_WINDOWS_ATTRIBUTION_LIMITED',identity=read(M/'identity.json'),linked_import_count=count,fast_uint64_max_by_import={k:v for k,v in fast_max_by_import.items() if v},generic_zero_target_fallback_entries=fallback_entries,environment_differences=envdiff,clocks_thermal_boundary_observations=clocks,abi_bank=read(O/'bank/receipt.json'),native_bank=read(O/'bank/native-counter.json'),failed_attempt='out/t3081/failed-usr2: exit48 before restoration; owned SIGUSR2 collision corrected to realtime40/41',control_identity=read(C/'identity.json'),windows=windows,control=control,measured=measured,control_cpu_range_ms_per_flip=[min(r['cpu_ms_per_flip'] for r in control),max(r['cpu_ms_per_flip'] for r in control)],measured_cpu_range_ms_per_flip=[min(r['cpu_ms_per_flip'] for r in measured),max(r['cpu_ms_per_flip'] for r in measured)],observed_overhead_percent=delta,descriptive_overhead_extremes_percent=[100*(min(r['cpu_ms_per_flip'] for r in measured)/max(r['cpu_ms_per_flip'] for r in control)-1),100*(max(r['cpu_ms_per_flip'] for r in measured)/min(r['cpu_ms_per_flip'] for r in control)-1)],fresh_control_samples=dict(total=sum(control_samples.values()),bridge=control_samples['_recomp_call_shim']),samples=dict(per_symbol=dict(samples.most_common()),total=sum(totals),windows=totals,bridge=samples['_recomp_call_shim'],counter=sum(v for k,v in samples.items() if k.startswith('t3081_event')),generic_hook=sum(v for k,v in samples.items() if k.startswith('t3081_generic_event'))),unknown_import_entries=sum(r['entries'] for r in allrows if r['import_name']=='UNRESOLVED_SITE'),all_thread_totals_by_route={route:dict(entries=sum(r['entries'] for r in allrows if r['route']==route),returns=sum(r['returns'] for r in allrows if r['route']==route),uint64_max=sum(r['uint64_max'] for r in allrows if r['route']==route)) for route in ['fast','generic']},top_destinations=top[:30],single_optimization_target=None,missing_attribution='Counts establish traffic per import and actual fast destination; self CPU samples in the shared bridge lack caller/import stacks or per-import service times. No defensible single CPU-saving target from frequency alone.',limits=['Fresh original control then instrumented block; not alternating pairs or locked clocks. Overhead is observed block difference, not isolated causal cost.','Counts enabled envelope surrounds simpleperf recording and extends by ADB startup/stop latency; recorded observer boundaries retained. No interpolation.','Boundary entry/return imbalance retained for in-flight calls; thread exits such as pthread_exit may not return.','Generic destination is emitted shim or site-based host dispatch; no per-service CPU attribution.','Atomic counter activity and extra C calls perturb execution; dumps occur disabled outside windows. Atomic/libc helpers shared with other code cannot be fully charged to the counter from self PCs.','Native pthread TIDs, not guest logical fibers. No kernel CPU samples or Switch/GPU conclusions.'],counter_envelope=[dict(window=w['window'],enable_observer=w['enable_observer'],disable_observer=w['disable_observer'],span=w['disable_observer']-w['enable_observer']) for w in cap['windows']],evidence={str(p.relative_to(O)):sha(p) for d in [M,C] for p in d.iterdir() if p.is_file() and (p.suffix in ['.bin','.csv','.perf'] or p.name in ['thor.elf','thor.map','capture.json','identity.json'])})
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(dict(overhead=delta,control_median=statistics.median(r['cpu_ms_per_flip'] for r in control),measured_median=statistics.median(r['cpu_ms_per_flip'] for r in measured),route_entries=receipt['all_thread_totals_by_route'],main_top=top[:2],fast_max=receipt['fast_uint64_max_by_import'],generic_fallback_entries=fallback_entries),indent=2))
