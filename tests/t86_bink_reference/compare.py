from pathlib import Path
import json,sys
# Recompute both YUV sources using exactly the same full-range BT.601 equation.
p=Path(sys.argv[1]);r=json.loads(p.read_text())
def rgb(y,u,v):return [max(0,min(255,y+1.402*(v-128))),max(0,min(255,y-.34414*(u-128)-.71414*(v-128))),max(0,min(255,y+1.772*(u-128)))]
for b in r['blocks']:
 for prefix,key in [('KB2j','KB2j_YUV'),('gpu','gpu_YUV')]:
  c=rgb(*b[key]);assert c==b[prefix+'_RGB_float'];assert [abs(a-v) for a,v in zip(c,b['RAD_RGB'])]==b[prefix+'_RAD_abs_delta']
print('numeric conversion verified')
