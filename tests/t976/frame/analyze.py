import argparse, collections, hashlib, importlib.util, json, math, re, statistics
from pathlib import Path

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fields(line): return dict(re.findall(r'(\w+)=([^\s]+)',line))
def proc(text):
 a=text.index('('); b=text.rindex(')'); v=text[b+2:].split()
 return dict(tid=int(text[:a].strip()),name=text[a+1:b],ticks=int(v[11])+int(v[12]),start=int(v[19]),cpu=int(v[36]))
def summary(values):
 if len(values)!=8 or any(v is None or v<=0 for v in values):return {'status':'INCOMPLETE','values':values}
 ratios=[values[1]/values[0],values[2]/values[3],values[5]/values[4],values[6]/values[7]]
 logs=list(map(math.log,ratios)); mid=statistics.mean(logs); half=3.182446305*statistics.stdev(logs)/2
 ci=[math.exp(mid-half),math.exp(mid+half)];noise=max([math.exp(abs(x))-1 for x in logs]+[math.exp(abs(math.log(x)))-1 for x in ci])
 return dict(status='COMPLETE',ratios=ratios,CI95=ci,geometric_mean=math.exp(mid),noise=noise,G=max(.15,3*noise),stable=ci[0]>=.9 and ci[1]<=1.1 and all(.85<=x<=1.15 for x in ratios))
def thread_delta(a,b,hz):
 if a is None or b is None:return None
 if (a['tid'],a['start'])!=(b['tid'],b['start']):return None
 if b['ticks']<a['ticks']:raise ValueError('decreasing thread CPU')
 return (b['ticks']-a['ticks'])/hz

def analyze_run(base):
 d=base/'device';text=(d/'startup.log').read_text();res=json.loads((base/'result.json').read_text())
 marks=[fields(l) for l in text.splitlines() if l.startswith('T976_BOUNDARY ')]
 main=[fields(l) for l in text.splitlines() if l.startswith('T886_MAIN_PROGRESS ')]
 assert [int(m['flip']) for m in marks]==[30,150]
 assert [int(m['flip']) for m in main]==[30,150]
 assert len({m['tid'] for m in marks+main})==1 and marks[0]['tid']==marks[0]['pid']==(d/'guest.pid').read_text().strip()
 assert marks[0]['lifetime']==marks[1]['lifetime'] and int(marks[0]['lifetime'])>0
 assert all(m['rusage_rc']=='0' and int(m['before_ns'])<=int(m['wall_ns'])<=int(m['after_ns']) for m in marks)
 delta=lambda k:(int(marks[1][k])-int(marks[0][k]))/1e9
 cpu=delta('cpu_ns');wall=delta('wall_ns');process_cpu=delta('process_ns');assert min(cpu,wall,process_cpu)>0
 rolemap=collections.defaultdict(set)
 for l in text.splitlines():
  if l.startswith('T976_BOUNDARY ') and fields(l)['flip']=='150':break
  if l.startswith('T84_ROLE '):
   f=fields(l);rolemap[int(f['tid'])].add(f.get('role','unknown')+':slot='+f.get('slot','unknown'))
 snapshots=[];times=[];freq=[];cpus=[]
 for flip,m in zip([30,150],marks):
  ext=proc((d/f'boundary{flip}.main.stat').read_text());assert ext['tid']==int(m['tid']) and ext['start']==int(m['lifetime'])
  assert (d/f'boundary{flip}.snapshot.rc').read_text().strip()=='0'
  b=d/f'boundary{flip}.threads';s={}
  acq=(b/'acquisition.txt').read_text();tm=fields(acq.splitlines()[-1]);hz=int(tm['clk_tck']);assert hz==100
  tm={k:int(v) for k,v in tm.items()};tm['delay_after_boundary_ns']=tm['begin_ns']-int(m['after_ns']);assert tm['delay_after_boundary_ns']>=0
  for f in b.glob('thread-*.stat'):
   try:t=proc(f.read_text())
   except (ValueError,IndexError):continue
   st=f.with_suffix('.status').read_text();match=re.search(r'Cpus_allowed_list:\s*([^\n]+)',st)
   t['affinity']=match.group(1) if match else None;s[t['tid']]=t
  snapshots.append(s);times.append(tm);cpus.append(proc((b/'process.stat').read_text()))
  freq.append({f.stem:int(f.read_text()) if f.read_text().strip().isdigit() else None for f in b.glob('cpu*.freq')})
 threads=[];roles=collections.defaultdict(float)
 for tid in sorted(set(snapshots[0])|set(snapshots[1])):
  a=snapshots[0].get(tid);b=snapshots[1].get(tid);sec=thread_delta(a,b,hz)
  aliases=sorted(rolemap[tid]);guest=[s for s in aliases if s.startswith('guest:')]
  role='principal' if tid==int(marks[0]['pid']) else '|'.join(guest or aliases) or 'unmapped'
  if sec is not None:roles[role]+=sec
  threads.append(dict(tid=tid,role=role,observed_role_aliases=aliases,cpu_seconds=sec,status='PERSISTENT_OBSERVED' if sec is not None else 'UNPAIRED_OR_REUSED_NO_IMPUTATION',at30=a,at150=b))
 events=[json.loads(l) for l in (d/'capture.journal').read_text().splitlines()];window=[];active=False
 for e in events:
  if e.get('kind')=='flip' and e['id']==30:active=True;continue
  if active and e.get('type')=='event':window.append(e)
  if e.get('kind')=='flip' and e['id']==150:break
 kinds=dict(collections.Counter(e['kind'] for e in window));bufs=[b for e in window for b in e.get('buffers',[])]
 work=dict(blocks_delta=int(main[1]['blocks'])-int(main[0]['blocks']),checkpoints=[m['checkpoint'] for m in main],event_counts=kinds,pm4_bytes=sum(b['size'] for b in bufs),pm4_buffers=len(bufs),journal_sha256=sha(d/'capture.journal'))
 functional=res['complete'] and res['sealed'] and not res['faults'] and res['returncode']=='143' and res['stop_reason']=='intentional_after_seal'
 polled_process=(cpus[1]['ticks']-cpus[0]['ticks'])/hz
 return dict(run=base.name,functional=functional,main_cpu_seconds=cpu,main_cpu_ms_per_flip=cpu*1000/120,wall_seconds=wall,wall_ms_per_flip=wall*1000/120,process_cpu_seconds=process_cpu,process_cpu_ms_per_flip=process_cpu*1000/120,process_cpu_percent=process_cpu/wall*100,main_user_seconds=(int(marks[1]['user_us'])-int(marks[0]['user_us']))/1e6,main_kernel_seconds=(int(marks[1]['kernel_us'])-int(marks[0]['kernel_us']))/1e6,boundaries=marks,boundary_clock_brackets_ns=[int(m['after_ns'])-int(m['before_ns']) for m in marks],snapshot_acquisition=times,snapshot_within_limits=all(t['delay_after_boundary_ns']<=250000000 and t['end_ns']-t['begin_ns']<=100000000 for t in times),threads=threads,role_cpu_seconds_observed=dict(roles),persistent_thread_cpu_sum=sum(roles.values()),polled_process_cpu_seconds=polled_process,unattributed_or_skew_cpu_seconds=polled_process-sum(roles.values()),frequencies_khz=freq,work=work)

def report(root):
 p=json.loads((root/'preregistration.json').read_text())
 for path,digest in p['pins'].items():assert sha(path)==digest,path
 rows=[]
 for name in p['runs']:
  try:
   row=analyze_run(root/name)
   ex=json.loads((root/name/'execution.json').read_text());assert ex['binary_sha256']==p['binary_sha256'] and ex['environment']==p['environment']
   row['errors']=[]
  except Exception as e:row=dict(run=name,functional=False,errors=[repr(e)])
  rows.append(row)
 metrics={k:summary([r.get(k) for r in rows]) for k in ['main_cpu_seconds','process_cpu_seconds','wall_seconds']}
 work=[]
 for i in range(4):
  a,b=rows[2*i:2*i+2]
  if p['pair_order'][i]=='BA':a,b=b,a
  try:
   aw,bw=a['work'],b['work'];ratios={k:bw[k]/aw[k] if aw[k] else None for k in ['blocks_delta','pm4_bytes','pm4_buffers']}
   comparable=all(x is not None and .9<=x<=1.1 for x in ratios.values()) and aw['event_counts']==bw['event_counts']
   work.append(dict(ratios=ratios,event_counts_A=aw['event_counts'],event_counts_B=bw['event_counts'],coarse_within_limits=comparable,checkpoint_equal=aw['checkpoints']==bw['checkpoints']))
  except KeyError:work.append(dict(coarse_within_limits=False,error='missing work'))
 status=all(r['functional'] and not r['errors'] for r in rows)
 out=dict(runs=rows,metrics=metrics,work_pairs=work,functional_passes=sum(r['functional'] for r in rows),complete=status,work_equivalence_certified=False,coarse_work_comparable=all(w['coarse_within_limits'] for w in work),production_optimization=False,verdict='DESCRIPTIVE_BANK_ONLY',limits=p['limits'])
 (root/'analysis.json').write_text(json.dumps(out,indent=2)+'\n')
 print(json.dumps({k:v for k,v in out.items() if k not in ['runs','limits']},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);a=p.parse_args();report(a.out)
