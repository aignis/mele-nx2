from pathlib import Path
import json,math
from array import array
b=Path(__file__).parent
a=json.loads((b.parent/'t415/analysis.json').read_text());vs=[v['gl_Position'] for v in a['vertices']];v=[(960+960*x/w,540-540*y/w,z/w) for x,y,z,w in vs]
mask=(b/'baseline/draw-0027-stencil.bin').read_bytes();depth=array('f');depth.frombytes((b/'baseline/draw-0015-depth.bin').read_bytes())
front={};back={}
for k in range(0,len(a['indices']),3):
 p,q,r=[v[i] for i in a['indices'][k:k+3]];det=(q[1]-r[1])*(p[0]-r[0])+(r[0]-q[0])*(p[1]-r[1]);out=front if det>0 else back
 for y in range(max(0,math.floor(min(p[1],q[1],r[1]))),min(1080,math.ceil(max(p[1],q[1],r[1])))):
  for x in range(max(0,math.floor(min(p[0],q[0],r[0]))),min(1920,math.ceil(max(p[0],q[0],r[0])))):
   i=y*1920+x
   if not mask[i]:continue
   u=((q[1]-r[1])*(x+.5-r[0])+(r[0]-q[0])*(y+.5-r[1]))/det
   t=((r[1]-p[1])*(x+.5-r[0])+(p[0]-r[0])*(y+.5-r[1]))/det
   if u>=0 and t>=0 and u+t<=1:out[i]=u*p[2]+t*q[2]+(1-u-t)*r[2]
def stats(v):
 v=sorted(v);return dict(count=len(v),min=v[0],median=v[len(v)//2],max=v[-1]) if v else None
res=dict(method='CPU float32 VS evaluation from T415, CPU triangle interpolation at GPU pixel centers; depth values read back from Vulkan D32 depth aspect. Front/back labels by screen determinant, not GPU capture of gl_Position.',depth=stats(d for d,m in zip(depth,mask) if m),vertex_zw=[x[2] for x in v],faces={})
for name,d in [('positive_screen_area',front),('negative_screen_area',back)]:res['faces'][name]=dict(zw=stats(d.values()),zw_minus_depth=stats(z-depth[i] for i,z in d.items()),less_equal=sum(z<=depth[i] for i,z in d.items()))
(b/'depth-comparison.json').write_text(json.dumps(res,indent=2));print(json.dumps(res,indent=2))
