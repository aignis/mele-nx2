from pathlib import Path
import json,re,struct,mmap,collections,argparse,math
W=Path('/mnt/v/masseffect/me1-sw2/out/t1198/time');S=struct.Struct('<16Q')
def signed(x):return x if x<2**63 else x-2**64
def load(p):
 f=p.open('rb');m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ);h=S.unpack_from(m);assert h[0]==0x3131393854494d45 and h[1] in [2,3]
 assert len(m)==128*(h[5]+1),(p,len(m),h[5]);return f,m,h
def log_boundaries(d):
 s=(d/'startup.log').read_text(errors='replace');b={}
 for line in s.splitlines():
  if line.startswith('T976_BOUNDARY '):
   x=dict(re.findall(r'(\w+)=([^ ]+)',line));b[int(x['flip'])]={k:int(v) for k,v in x.items()}
 return s,b

def analyze(run):
 d=W/run/'device';text,b=log_boundaries(d);assert 30 in b and 150 in b
 result={'run':run,'mode':json.loads((W/run/'execution.json').read_text())['mode'],'boundaries':b,'gate_30_150':True,'sealed':'T899_CAPTURE_SEALED' in text,'windows':{},'threads':[],'phase':{},'losses':{}}
 for name,lo,hi in [('warm',b[30]['wall_ns'],b[150]['wall_ns']),('after150',b[150]['wall_ns'],b[150]['wall_ns']+30_000_000_000)]:
  result['windows'][name]={'lo_ns':lo,'hi_ns':hi,'wall_ms':(hi-lo)/1e6,'principal_cpu_ms':(b[150]['cpu_ns']-b[30]['cpu_ns'])/1e6 if name=='warm' else None,'frames':120 if name=='warm' else None,'exclusive_wall_ms':dict.fromkeys(['guest_runtime','hle','poll','suspension_sync','observer','unattributed'],0.0),'exclusive_cpu_ms':dict.fromkeys(['guest_runtime','hle','poll','suspension_sync','observer','unattributed'],0.0),'episodes':{'complete':0,'left_censored':0,'right_censored':0,'overlap_wall_ms':0.,'overlap_cpu_ms':0.,'zero':0,'nonzero':0},'objects':{},'boundary_cpu_uncertainty_ms':0.0,'max_boundary_interval_ms':0.0}
 if result['mode']!='on':return result
 episode_file=(W/run/'episodes.jsonl').open('w')
 main_tid=b[30]['tid'];all_main_flips=[];submits=[];max_main=0
 for p in sorted(d.glob('time-*.bin')):
  f,m,h=load(p);tid=h[3];main=tid==main_tid;snaps=collections.defaultdict(list);active={};current=None;stack=[];known=False;prev=None;episode_id=0;groups={};counts=collections.Counter();bad=0
  result['threads'].append({'tid':tid,'initial_slot':signed(h[4]),'records':h[5],'reentrant_drops':h[6],'capacity_drops':h[8],'episode_table_overflows':h[9],'clock_cpu_over_wall_ns':h[13],'last_hook_ns':h[14],'last_hook_cpu_ns':h[15],'first_ns':h[7]})
  result['losses'][str(tid)]={'reentrant':h[6],'capacity':h[8],'episode_table':h[9],'incomplete_at_stop':[],'commit_errors':0,'scope_overflow':h[10],'scope_mismatch':h[11],'orphan_return':h[12]}
  def emit_episode(ep,end=None):
   last=ep['last'];end=end or last;ep['end_ns']=end[0];ep['end_cpu_ns']=end[1];ep['complete']=ep.get('complete',False);ep['wall_ms']=(end[0]-ep['start_ns'])/1e6;ep['cpu_ms']=(end[1]-ep['start_cpu_ns'])/1e6
   episode_file.write(json.dumps(ep)+'\n')
   if not main:return
   for win in result['windows'].values():
    lo,hi=win['lo_ns'],win['hi_ns'];a=max(lo,ep['start_ns']);z=min(hi,end[0]);
    if z<=a:continue
    q=win['episodes'];full=ep['complete'] and ep['start_ns']>=lo and end[0]<=hi
    if full:q['complete']+=1
    if ep['start_ns']<lo:q['left_censored']+=1
    if end[0]>hi or not ep['complete']:q['right_censored']+=1
    q['overlap_wall_ms']+=(z-a)/1e6
    # CPU at partial-window edges is interpolated; expose bound separately.
    fraction=(z-a)/max(1,end[0]-ep['start_ns']);q['overlap_cpu_ms']+=ep['cpu_ms']*fraction
    if not full:win['boundary_cpu_uncertainty_ms']+=ep['cpu_ms']
    for k in ['zero','nonzero']:
     if full:q[k]+=ep.get(k+'_count',0)
    gkey=f'{tid}:0x{ep["object"]:x}:slot{ep["slot"]}';g=win['objects'].setdefault(gkey,{'tid':tid,'object':ep['object'],'slot':ep['slot'],'episodes':0,'complete':0,'wall_ms':0.,'cpu_ms':0.,'first_fields':ep.get('first_fields'),'last_fields':None});g['episodes']+=1;g['complete']+=full;g['wall_ms']+=(z-a)/1e6;g['cpu_ms']+=ep['cpu_ms']*fraction;g['last_fields']=ep.get('last_fields')
  def category():
   if stack:return 'suspension_sync' if stack[-1]==6 else 'hle'
   if active:return 'poll'
   return 'guest_runtime' if known else 'unattributed'
  def interval(w,c,z,cc,cat):
   if not main or z<w or cc<c:return
   wall=z-w;cpu=cc-c
   for win in result['windows'].values():
    a=max(w,win['lo_ns']);b0=min(z,win['hi_ns']);
    if b0<=a:continue
    part=(b0-a)/max(1,wall);pcpu=cpu*part;pw=b0-a
    # Off-CPU cannot be localized inside the interval without scheduler tracing.
    # Account its duration exclusively, leaving a CPU-over-wall clock skew residual.
    accounted=min(pcpu,pw);win['exclusive_cpu_ms'][cat]+=pcpu/1e6;win['exclusive_wall_ms'][cat]+=accounted/1e6;win['exclusive_wall_ms']['suspension_sync']+=max(0,pw-pcpu)/1e6
    if a!=w or b0!=z:win['boundary_cpu_uncertainty_ms']+=cpu/1e6
  for i in range(h[5]):
   e=S.unpack_from(m,128*(i+1));w,c,we,ce,k,obj,val,slot,*rest=e;slot=signed(slot);guest_sp=e[13]
   if e[15]!=i+1:result['losses'][str(tid)]['commit_errors']+=1;break
   if k==20:snaps[obj].append((w,val,e[8]))
   counts[k]+=1
   if k==8:known=True
   if k in [4,6]:stack.append(k)
   if k in [5,7]:
    expected=4 if k==5 else 6
    if stack and stack[-1]==expected:stack.pop()
    else:bad+=1;known=False
   key=(obj,guest_sp)
   if k==1:
    if key not in active:
     episode_id+=1;active[key]={'tid':tid,'slot':slot,'object':obj,'guest_rsp':guest_sp,'id':episode_id,'start_ns':we,'start_cpu_ns':ce,'zero_times':[],'nonzero_times':[],'first_fields':list(e[8:12]) if e[12]==15 else None,'last':(we,ce)}
    current=key
   if k==2:
    if key in active:
     active[key]['zero_count']=e[8];active[key]['nonzero_count']=e[9];active[key]['last']=(we,ce)
    else:bad+=1
   if k==3:
    if key in active:
     ep=active.pop(key);ep['complete']=True;ep['last_fields']=list(e[8:12]) if e[12]==15 else None;emit_episode(ep,(w,c))
    else:bad+=1
   if k==9:all_main_flips.append((val,w,c))
   if k==12:submits.append((tid,w))
   for ep in active.values():ep['last']=(we,ce)
   prev=(we,ce)
   if main:max_main=we
  if main:
   categories=['guest_runtime','hle','poll','suspension_sync','observer','unattributed']
   import bisect
   for category,rows in snaps.items():
    times=[row[0] for row in rows]
    for win in result['windows'].values():
     def at(t):
      j=bisect.bisect_left(times,t)
      if j==0:return rows[0][1:],0
      if j==len(rows):return rows[-1][1:],max(0,t-times[-1])
      a,b0=rows[j-1],rows[j];f=(t-a[0])/max(1,b0[0]-a[0]);return (a[1]+f*(b0[1]-a[1]),a[2]+f*(b0[2]-a[2])),b0[0]-a[0]
     lo,unc1=at(win['lo_ns']);hi,unc2=at(win['hi_ns']);win['exclusive_wall_ms'][categories[category]]=(hi[0]-lo[0])/1e6;win['exclusive_cpu_ms'][categories[category]]=(hi[1]-lo[1])/1e6;win['boundary_cpu_uncertainty_ms']+=(unc1+unc2)/1e6;win['max_boundary_interval_ms']=max(win['max_boundary_interval_ms'],unc1/1e6,unc2/1e6)
  for key,ep in active.items():emit_episode(ep);result['losses'][str(tid)]['incomplete_at_stop'].append({'object':key[0],'rsp':key[1]})
  result['losses'][str(tid)]['unbalanced_edges']=bad;result['threads'][-1]['kinds']=dict(counts);result['threads'][-1]['unclosed_hle_sync']=stack
  m.close();f.close()
 episode_file.close()
 for name,win in result['windows'].items():
  lo,hi=win['lo_ns'],win['hi_ns'];win['flips_observed']=sum(lo<=w<hi for _,w,_ in all_main_flips);win['gnm_submit_family_calls']=sum(lo<=w<hi for _,w in submits)
  if name=='after150':win['frames']=sum(lo<w<=hi and value>150 for value,w,_ in all_main_flips)
  win['exclusive_wall_ms']['unattributed']+=max(0,win['wall_ms']-sum(win['exclusive_wall_ms'].values()))
  win['cpu_ms']=sum(win['exclusive_cpu_ms'].values());den=win['frames'];win['wall_ms_per_frame']=win['wall_ms']/den if den else None;win['cpu_ms_per_frame']=win['cpu_ms']/den if den else None
  win['loop_wall_fraction']=win['episodes']['overlap_wall_ms']/win['wall_ms'];win['loop_cpu_fraction']=win['episodes']['overlap_cpu_ms']/win['cpu_ms'] if win['cpu_ms'] else None;win['loop_ms_per_frame']=win['episodes']['overlap_wall_ms']/den if den else None;win['at_least_30_percent']=win['loop_wall_fraction']>=.30;win['coverage_reaches_end']=max_main>=hi
 result['phase']={'warm':'30->150 capture with flip/submit evidence; PM4 classification pending','after150':'continuing guest after journal seal; 3D scene not established','main_tid':main_tid,'last_main_event_ns':max_main,'postseal_flips':sum(v>150 for v,_,_ in all_main_flips),'postseal_gnm_submit_family_calls':sum(w>b[150]['wall_ns'] for _,w in submits)}
 return result
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('runs',nargs='+');a=p.parse_args()
 for run in a.runs:
  result=analyze(run);(W/run/'analysis.json').write_text(json.dumps(result,indent=2)+'\n');print(run,json.dumps({k:{x:v[x] for x in ['wall_ms','cpu_ms','loop_wall_fraction','loop_cpu_fraction','frames','coverage_reaches_end'] if x in v} for k,v in result['windows'].items()}),flush=True)
