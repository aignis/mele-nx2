"""Draft normalized whole-frame accounting for #860; producer adapter pending.
python scripts/t3188/read.py INPUT.json OUTPUT.json
Wait spans must be producer-split at actual cuts, mutually exclusive and use
main-thread CPU endpoints. All CPU snapshots are absolute ticks, frequency Hz;
wall timestamps and output costs are integer ns. Never infer the final cut.
"""
import json,sys
from pathlib import Path

def require(ok,why):
 if not ok:raise ValueError(why)
def number(n):return type(n) is int and n>=0
def key(t):return (t['handle'],t['generation'])
def thread_map(c):
 out={};cp=[]
 for t in c['threads']:
  k=key(t);require(k not in out,'duplicate thread/CP alias')
  require(all(number(t[x]) for x in ('handle','generation','ticks','frequency_hz')) and t['handle']>0 and t['generation']>0,'invalid thread identity')
  out[k]=t
  if 'CP' in t['roles']:cp.append(k)
 require(len(cp)<=1,'CP counted more than once');return out

def analyze(d):
 require(d['schema']=='T3188-normalized-draft','unsupported draft schema')
 cuts={}
 for c in d['cuts']:
  require(c['id'] not in cuts,'duplicate cut');thread_map(c);cuts[c['id']]=c
 rows=[];used=set()
 for frame in d['frames']:
  pair=(frame['begin_cut'],frame['end_cut']);require(pair not in used,'duplicate frame interval');used.add(pair)
  issues=[];row=dict(frame=frame['frame'],begin_cut=pair[0],end_cut=pair[1],complete=False,issues=issues)
  if pair[0] not in cuts or pair[1] not in cuts:
   issues.append('missing measured endpoint; no last-ticket interpolation');rows.append(row);continue
  a,b=(cuts[k] for k in pair);require(b['ordinal']==a['ordinal']+1,'nonconsecutive RV_FRAME cuts')
  wall=b['wall_ns']-a['wall_ns'];require(wall>0,'nonmonotonic cut wall')
  ta,tb=thread_map(a),thread_map(b);roster=[tuple(k) for k in frame['expected_threads']]
  require(len(roster)==len(set(roster)),'duplicate expected thread')
  thread_rows=[];main=None;cp_count=0
  for k in sorted(set(roster)|set(ta)|set(tb)):
   aa,bb=ta.get(k),tb.get(k);roles=sorted(set((aa or bb)['roles'])) if aa or bb else []
   t=dict(handle=k[0],generation=k[1],roles=roles,cpu_ns=None,covered=False)
   if 'CP' in roles:cp_count+=1
   if not aa or not bb:issues.append('thread endpoint missing '+str(k))
   elif aa['roles']!=bb['roles'] or aa['valid'] is not True or bb['valid'] is not True or not aa['frequency_hz'] or aa['frequency_hz']!=bb['frequency_hz'] or bb['ticks']<aa['ticks']:issues.append('thread read/identity/frequency invalid '+str(k))
   else:
    t.update(cpu_ns=(bb['ticks']-aa['ticks'])*1000000000//aa['frequency_hz'],covered=True)
    require(t['cpu_ns']<=wall,'thread CPU exceeds wall')
   if 'main' in roles:
    require(main is None,'multiple main threads');main=(t,aa,bb)
   thread_rows.append(t)
  require(cp_count<=1,'CP counted more than once across interval')
  if not frame['roster_complete']:issues.append('game-thread roster incomplete')
  if not cp_count:issues.append('CP coverage absent')
  row.update(wall_ns=wall,thread_cpu=thread_rows,main_cpu_ns=None,wait_nonexecuting_ns={},unattributed_nonexecuting_ns=None)
  if main is None or not main[0]['covered']:
   issues.append('main CPU endpoints missing/invalid');rows.append(row);continue
  mt,ma,mb=main;row['main_cpu_ns']=mt['cpu_ns'];freq=ma['frequency_hz'];spans=sorted(frame['wait_spans'],key=lambda x:x['begin_wall_ns']);last_wall=a['wall_ns'];last_cpu=ma['ticks'];cpu_wait=0;waits={}
  for s in spans:
   require(s['exclusive'] is True,'wait scopes not exclusive')
   require(s['main_handle']==ma['handle'] and s['main_generation']==ma['generation'] and s['frequency_hz']==freq,'foreign wait thread/frequency')
   lo,hi=s['begin_wall_ns'],s['end_wall_ns'];ca,cb=s['begin_main_ticks'],s['end_main_ticks']
   require(a['wall_ns']<=lo<=hi<=b['wall_ns'] and lo>=last_wall,'overlapping/out-of-frame wait spans')
   require(ma['ticks']<=ca<=cb<=mb['ticks'] and ca>=last_cpu,'overlapping/nonmonotonic wait CPU')
   if s['valid'] is not True:issues.append('invalid wait CPU read '+s['type']);continue
   cpu=(cb-ca)*1000000000//freq;off=(hi-lo)-cpu;require(off>=0,'wait CPU exceeds wait wall')
   waits[s['type']]=waits.get(s['type'],0)+off;cpu_wait+=cpu;last_wall=hi;last_cpu=cb
  require(cpu_wait<=mt['cpu_ns'],'wait CPU counted more than once')
  remainder=wall-mt['cpu_ns']-sum(waits.values());require(remainder>=0,'main CPU/wait double counting')
  row['wait_nonexecuting_ns']=waits
  if not frame['waits_complete']:issues.append('wait intervals not fully covered')
  else:row['unattributed_nonexecuting_ns']=remainder
  row['complete']=not issues;rows.append(row)
 return dict(complete=bool(rows) and all(r['complete'] for r in rows),scope='Normalized measured frame cuts; producer adapter and whole session still pending',frames=rows,limits=['Frame wall = main CPU + exclusive wait nonexecuting + unattributed nonexecuting, only with covered endpoints/waits.','Thread CPU, including CP once, is separate and may overlap main; never add it to frame wall.','A third ticket completion is not the final RV_FRAME endpoint. Missing endpoints/threads remain unknown.'])
def read_original(path):
 import importlib.util
 p=Path(__file__).parents[1]/'t3191/read.py';s=importlib.util.spec_from_file_location('frame_original',p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m.read(path)

if __name__=='__main__':
 try:r=analyze(json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')))
 except (ValueError,KeyError,TypeError) as e:r=dict(complete=False,reasons=[str(e)])
 Path(sys.argv[2]).write_text(json.dumps(r,indent=2)+'\n');print('complete',r['complete'])

