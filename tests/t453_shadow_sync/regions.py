from pathlib import Path
import json,collections
b=Path(__file__).resolve().parent
# Screen-space ROIs are deliberately interior rectangles, not anatomical masks.
rois={'face':[1510,210,1570,285],'armor':[1430,360,1630,550],'hair':[1490,140,1560,175]}
r={}
for sex in ['female','male']:
 d=b/sex;r[sex]={'roi_xyxy':rois,'draws':{}}
 for i in range(35,41):
  a=(d/f'draw-{i-1:04d}-rt0.bin').read_bytes();c=(d/f'draw-{i:04d}-rt0.bin').read_bytes()
  entry={}
  for name,(x0,y0,x1,y1) in rois.items():
   offsets=[4*(y*1920+x) for y in range(y0,y1) for x in range(x0,x1)]
   entry[name]={'pixels':len(offsets),'changed_from_previous':sum(a[j:j+4]!=c[j:j+4] for j in offsets)}
   f=d/'draw-0016-rt0.bin'
   if f.exists():
    v=f.read_bytes();entry[name]['different_from_draw16']=sum(v[j:j+4]!=c[j:j+4] for j in offsets)
  r[sex]['draws'][str(i)]=entry
(b/'regions.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
