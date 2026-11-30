from pathlib import Path
import json,re,struct,collections,bisect,argparse
W=Path('/mnt/v/masseffect/me1-sw2/out/t1198/time')
def enrich(run):
 d=W/run/'device';p=W/run/'analysis.json';r=json.loads(p.read_text());lines=(d/'startup.log').read_text(errors='replace').splitlines();flips=[];roles=collections.defaultdict(set)
 for line in lines:
  if line.startswith('T886_FLIP '):flips.append({k:int(v) for k,v in re.findall(r'(?<!\w)(id|ns|tid|slot|pads|submits)=(\d+)',line)})
  if line.startswith('T84_ROLE '):
   x=dict(re.findall(r'(\w+)=([^ ]+)',line));slot=int(x['slot'])
   if slot!=-999:roles[int(x['tid'])].add(slot)
 for flip in flips:roles[flip['tid']].add(flip['slot'])
 taskrows=collections.defaultdict(list);now=0;last=None
 for line in (d/'tasks.log').read_text(errors='replace').splitlines():
  if re.match(r'^\d+\.\d+ \d+\.\d+$',line):now=int(float(line.split()[0])*1e9);continue
  m=re.match(r'^(\d+) \((.*)\) (.+)$',line)
  if m:
   tid=int(m[1]);v=m[3].split();row={'ns':now,'tid':tid,'name':m[2],'user_ticks':int(v[11]),'system_ticks':int(v[12]),'start_ticks':int(v[19])};taskrows[tid].append(row);last=row
  elif re.match(r'^\d+ \d+ \d+$',line) and last is not None:
   last['runtime_ns'],last['runqueue_ns'],last['switches']=map(int,line.split());last=None
 def bracket(rows,t):
  times=[x['ns'] for x in rows];i=bisect.bisect_left(times,t)
  if i==0:return rows[0],rows[0]
  if i>=len(rows):return rows[-1],rows[-1]
  return rows[i-1],rows[i]
 for name,win in r['windows'].items():
  lo,hi=win['lo_ns'],win['hi_ns'];selected=[x for x in flips if lo<x['ns']<=hi]
  # Native t886 timestamp is retained in both reference and observer binaries.
  frames=len([x for x in selected if name!='after150' or x['id']>150]);win['native_flip_records']=frames
  before=[x for x in flips if x['ns']<=lo];end=[x for x in flips if x['ns']<=hi]
  win['native_submit_counter_delta']=(end[-1]['submits']-(before[-1]['submits'] if before else 0)) if end else None
  win['pad_counter_first_last']=[(before[-1]['pads'] if before else 0),(end[-1]['pads'] if end else 0)]
  if name=='after150':win['frames']=frames
  win['thread_activity']=[]
  for tid,rows in taskrows.items():
   if rows[-1]['ns']<lo or rows[0]['ns']>hi:continue
   l0,l1=bracket(rows,lo);h0,h1=bracket(rows,hi)
   def interpolate(a,b,t,key):
    if a['ns']==b['ns']:return a.get(key,0)
    f=max(0.,min(1.,(t-a['ns'])/(b['ns']-a['ns'])));return a.get(key,0)+f*(b.get(key,0)-a.get(key,0))
   cpu=interpolate(h0,h1,hi,'runtime_ns')-interpolate(l0,l1,lo,'runtime_ns');rq=interpolate(h0,h1,hi,'runqueue_ns')-interpolate(l0,l1,lo,'runqueue_ns')
   win['thread_activity'].append({'tid':tid,'guest_slots':sorted(roles[tid]),'cpu_ms_1hz_estimate':cpu/1e6,'cpu_ms_lower':max(0,h0.get('runtime_ns',0)-l1.get('runtime_ns',0))/1e6,'cpu_ms_upper':max(0,h1.get('runtime_ns',0)-l0.get('runtime_ns',0))/1e6,'runqueue_ms_1hz_estimate':rq/1e6,'first_sample_ns':rows[0]['ns'],'last_sample_ns':rows[-1]['ns']})
  principal=r['boundaries']['30']['tid'];main=next(x for x in win['thread_activity'] if x['tid']==principal)
  if r['mode']!='on':win['cpu_ms']=win['principal_cpu_ms'] if name=='warm' else main['cpu_ms_1hz_estimate']
  den=win['frames'];win['cpu_ms_per_frame']=win['cpu_ms']/den if den else None;win['wall_ms_per_frame']=win['wall_ms']/den if den else None
  if r['mode']=='on':win['loop_ms_per_frame']=win['episodes']['overlap_wall_ms']/den if den else None
 # Only sealed command streams are captured, so no postseal 3D assertion.
 ops=collections.Counter();draws=collections.Counter();bad=0
 for line in (d/'capture.journal').read_text().splitlines():
  e=json.loads(line)
  if e.get('kind')!='submit':continue
  for b in e['buffers']:
   raw=(d/b['path']).read_bytes()
   if len(raw)%4:bad+=1;continue
   words=struct.unpack('<'+'I'*(len(raw)//4),raw);i=0
   while i<len(words):
    header=words[i];typ=header>>30;n=((header>>16)&16383)+2 if typ in [0,3] else 1
    if typ not in [0,2,3] or i+n>len(words):bad+=1;break
    if typ==3:
     op=(header>>8)&255;ops[hex(op)]+=1
     if op in [0x2d,0x27,0x22,0x24,0x36]:draws[hex(op)+':'+','.join(map(str,words[i+1:i+n]))]+=1
    i+=n
 movie=[{'line':i+1,'path':line} for i,line in enumerate(lines) if line.startswith('/app0/') and '.bik' in line.lower()]
 r['phase_evidence']={'opened_movie':movie,'sealed_pm4_opcodes':dict(ops),'sealed_pm4_draw_packets':dict(draws),'pm4_parse_errors':bad,'observation':'GLO_Relay_LOAD.bik opened before flip30; sealed stream emits a four-vertex DRAW_INDEX_AUTO per flip. Native flip/pad/submit activity retained past seal.','inference':'loading presentation while startup/content work continues; postseal is not evidence of a 3D scene. No postseal PM4 payload captured.','last_native_flip':flips[-1] if flips else None}
 r['clock_notes']={'exclusive_wall':'category CPU residency plus wall-minus-CPU assigned to suspension/sync at every instrumented interval; clock skew is clamped per interval and quantified per thread.','exclusive_cpu':'guest/runtime (includes untranslated host glue and bank fast paths), HLE, poll exclusive of nested HLE/sync, synchronization calls, observer, unassigned.','loop':'inclusive complete loop edges 0x6da47d to 0x6da490, includes predicate, helper 0x1cf4a00 and all repeated returns; not sum of sampled predicates.','observer':'record handler clocks/reads/counters measured; assembly spills, wrapper overhead and clock-read bias additionally present in reference contrast. Observer CPU is a lower bound on full perturbation.','snapshots':'10ms target between exports while instrumented events execute; long gaps and endpoint interpolation error exposed. Thread /proc activity is 1Hz and reports bounds.','object':'fields are independently safe reads; not atomic snapshots or writer/lifetime evidence.','censoring':'process externally stopped; published committed prefix only. Active episodes marked incomplete; after-last-hook tail remains unknown. Return counts crossing a window boundary are excluded from exact completed-window totals.'}
 p.write_text(json.dumps(r,indent=2)+'\n');return r
if __name__=='__main__':
 import sys
 for run in sys.argv[1:]:
  r=enrich(run);print(run,{k:{x:v.get(x) for x in ['frames','cpu_ms_per_frame','loop_ms_per_frame','loop_wall_fraction']} for k,v in r['windows'].items()})
