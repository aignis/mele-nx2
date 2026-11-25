from pathlib import Path
import sys,json,hashlib
root=Path(sys.argv[1]);up=Path(sys.argv[2]);o=Path(sys.argv[3]);patched=Path(sys.argv[4]);rows=[]
def function(s,signature):
 a=s.index(signature);b=s.index('{',a)+1;n=1
 while n:
  if s[b]=='{':n+=1
  elif s[b]=='}':n-=1
  b+=1
 return s[a:b]
s=(root/'runtime/switch/source/lift_dispatch.c').read_text();body=function(s,'void host_shim_hit(');(o/'dispatch_entry.inc').write_text(body+'\n');rows.append({'source':'runtime/switch/source/lift_dispatch.c','signature':'void host_shim_hit(','sha256':hashlib.sha256(body.encode()).hexdigest()});(o/'extracted.json').write_text(json.dumps(rows,indent=2))
