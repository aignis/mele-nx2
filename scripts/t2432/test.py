"""Synthetic perf records exercise the SAME ARM64 decoder used by live mmap."""
import json, struct, subprocess, sys
from collect import PCS, validate, reduce_hit, summarize

def run():
 binary=sys.argv[1]
 def decode(data,ok=True):
  p=subprocess.run(['qemu-aarch64-static',binary,'--decode'],input=data,capture_output=True)
  assert (p.returncode==0)==ok,(p.returncode,p.stderr)
  return [json.loads(x) for x in p.stdout.splitlines()]
 ids=[0,19,20,21,23,24,26,28,30]
 regs=[100+r for r in ids]
 sample=struct.pack('<IHHQIIQQ9Q',9,0,112,0x1234,4,7,123,2,*regs)
 rows=decode(sample)
 assert rows[0]['registers']=={f'x{r}':100+r for r in ids}
 assert rows[0]['ip']==0x1234 and rows[0]['tid']==7 and rows[0]['time']==123
 lost=struct.pack('<IHHQQ',2,0,24,1,37)
 assert decode(sample+lost)[-1]=={'hits':1,'lost':37}
 for bad in (sample[:7],sample[:-1],struct.pack('<IHH',9,0,7),sample[:32]+struct.pack('<Q',0)+sample[40:]): decode(bad,False)
 assert decode(sample*1001)[-1]['hits']==1000
 windows=[dict(duration=5,hits=1000,point=point,inherit=0,event_per_tid=True,lost=0) for point in PCS]
 assert validate(windows)
 def rejected(rows):
  try: validate(rows)
  except AssertionError: return
  raise AssertionError('invalid plan accepted')
 rejected(windows[:8]);bad=[dict(r) for r in windows];bad[0]['hits']=1001;rejected(bad)
 h={'slot':2,'tid':7,'time':12}
 s={2:dict(generation=4,stable=True,fn=1,arg=2,state=1,pthread=3,tid=7)}
 life=[dict(tid=7,start=10,end=20,stable=True)]
 assert reduce_hit(h,s,s,life)['association']=='slot'
 for field,value,reason in [('generation',5,'generation_changed'),('stable',False,'snapshot_unstable'),('pthread',4,'slot_changed'),('tid',8,'slot_changed')]:
  after={2:dict(s[2],**{field:value})};assert reduce_hit(h,s,after,life)['reason']==reason
 assert reduce_hit(h,s,s,life*2)['reason']=='tid_lifetime_ambiguous'
 assert reduce_hit(h,s,s,[])['reason']=='tid_lifetime_unproven'
 assert reduce_hit(h,s,s,[dict(life[0],end=None)])['association']=='discard'
 summary=summarize([dict(snapshot='before',slot=2,**s[2]),dict(snapshot='after',slot=2,**s[2]),dict(task_snapshot='before',tid=7,start_ticks=9),dict(task_snapshot='after',tid=7,start_ticks=9),dict(complete=True,lost=37),dict(pending_bytes=112,hit_cap=True)])
 assert summary['stable_slots']==[2] and summary['stable_tid_start_ticks']=={7:9}
 assert summary['lost']==37 and summary['pending_bytes']==112 and summary['hit_cap'] and summary['association']=='unproven'
 print('PASS ARM64 decoder: nine registers, losses=37, ABI/truncation rejection, 1000 cap; nine windows; identity and generation cuts')
if __name__=='__main__': run()

