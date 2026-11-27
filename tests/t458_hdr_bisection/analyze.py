from pathlib import Path
import struct,math,json,re
p=Path('/home/icasula/e3-t409-shepard-pc');b=p/'bank/t458'
rois={'face':(1510,210,1570,285),'armor':(1430,360,1630,550)}
def uf(x,m):
 e=x>>m;v=x&((1<<m)-1)
 return math.ldexp(v,1-15-m) if e==0 else math.ldexp(1+v/(1<<m),e-15) if e<31 else float('nan')
def rgb(v):return uf(v&2047,6),uf((v>>11)&2047,6),uf(v>>22,5)
def metric(f):
 raw=f.read_bytes();assert len(raw)==1920*1080*4,(str(f),len(raw))
 out={}
 for name,(x0,y0,x1,y1) in rois.items():
  vals=[rgb(struct.unpack_from('<I',raw,4*(y*1920+x))[0]) for y in range(y0,y1) for x in range(x0,x1)]
  out[name]=[sum(v[c] for v in vals)/len(vals) for c in range(3)]
 return out
r={}
for task in ['t455','t457']:
 d=p/'bank'/task/'female';r[task]={'draw40':metric(d/'draw-0040-rt0.bin')}
 if task=='t457':r[task]['before_cs']=metric(d/'before-cs-7cb68000.bin')
d=p/'bank/t457/female';log=(d/'run.log').read_text(errors='replace').splitlines();draws=[]
for line in log:
 m=re.match(r'RT draw=(\d+) slot=0 address=7cb68000 ',line)
 if m:
  i=int(m[1]);f=d/f'draw-{i:04d}-rt0.bin'
  if i>=35 and f.exists():draws.append({'draw':i,'rt':line,'metrics':metric(f)})
r['sequence']=draws
(b/'results.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
