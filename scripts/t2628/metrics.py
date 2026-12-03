"""Summarize cumulative R3 endpoints; output means, never sum overlapping thread times.
Usage: metrics.py FIRST_LOG LAST_LOG (each endpoint must contain all four classes).
"""
from pathlib import Path
import sys,json,re

def read(path):
 frames=[];objects={}
 for line in Path(path).read_text(errors='replace').splitlines():
  if 'R3_COUNTERS ' in line:
   frames.append(dict(re.findall(r'(\w+)=([^ ]+)',line)));objects={}
  elif 'R3_OBJECT ' in line:
   row=dict(re.findall(r'(\w+)=([^ ]+)',line));objects[int(row['class'])]=row
 assert frames and len(objects)==4,'Incomplete endpoint'
 return frames[-1],objects

a,oa=read(sys.argv[1]);b,ob=read(sys.argv[2])
def delta(x,y,key):
 value=int(y[key])-int(x[key]);assert value>=0,'Reset or reversed window';return value
frames=delta(a,b,'frame');valid=delta(a,b,'cp_valid_frames');cp=delta(a,b,'cp_cpu_ns')
result=dict(frames=frames,cp_valid_frames=valid,cp_active_cpu_ms_per_valid_frame=cp/valid/1e6 if valid else None,objects=[],limits='Indirect draw counts invocations, not subdraws; object/bind timers are wall time with waits. Independent counter loads; endpoints must use stable complete windows. No GPU timing or gain inferred.')
for k in range(4):
 x,y=oa[k],ob[k];calls=delta(x,y,'calls');emitted=delta(x,y,'emitted');ns=delta(x,y,'object_ns');binds=delta(x,y,'bind_calls');bind_ns=delta(x,y,'bind_ns')
 result['objects'].append(dict(class_id=k,attempts=calls,emitted_invocations=emitted,object_wall_us=ns/emitted/1000 if emitted else None,bind_wall_us=bind_ns/binds/1000 if binds else None))
print(json.dumps(result,indent=2))
