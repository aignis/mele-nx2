
from pathlib import Path
import sys,json,hashlib,statistics,math
from PIL import Image
original=Path(sys.argv[1]);replay=Path(sys.argv[2]);output=Path(sys.argv[3]);output.mkdir(exist_ok=True)
expected='718ce6b75ac6ec51a7bf4a933d69b736f01fff2016d479c483ce6db9955510b9'
assert hashlib.sha256(original.read_bytes()).hexdigest()==expected
im=Image.open(original);quad=(228,196,270,1948,1250,1944,1234,202)
def grid(image,ratio):
 # Camera-tolerant green dominance, not pixel identity or a codec validity test.
 image=image.resize((320,180),Image.Resampling.BILINEAR).crop((13,15,307,173))
 w,h=image.size;cells=[[] for _ in range(96)]
 for y in range(h):
  for x in range(w):
   rr,g,b=image.getpixel((x,y))[:3];flag=g>=40 and g>=ratio*max(rr,b,1)
   cells[(y*8//h)*12+x*12//w].append(int(flag))
 return [sum(v)/len(v) for v in cells],sum(map(sum,cells))/sum(map(len,cells))
def corr(a,b):
 aa=statistics.mean(a);bb=statistics.mean(b);den=math.sqrt(sum((x-aa)**2 for x in a)*sum((x-bb)**2 for x in b))
 return sum((x-aa)*(y-bb) for x,y in zip(a,b))/den if den else None
ref=Image.open(replay).convert('RGB');records=[]
for dx,dy in [(0,0),(-12,0),(12,0),(0,-12),(0,12)]:
 q=tuple(v+(dx if i%2==0 else dy) for i,v in enumerate(quad))
 screen=im.transform((1080,1920),Image.Transform.QUAD,q,resample=Image.Resampling.BILINEAR).rotate(90,expand=True).convert('RGB')
 if dx==dy==0:screen.save(output/'rectified-photo.png')
 for ratio in [1.2,1.4,1.8]:
  a,af=grid(screen,ratio);b,bf=grid(ref,ratio)
  records.append(dict(corner_translation=[dx,dy],green_ratio=ratio,photo_fraction=af,replay_fraction=bf,grid_correlation=corr(a,b),photo_grid=a,replay_grid=b))
result=dict(photo=dict(path=str(original),sha256=expected,size=list(im.size),exif_orientation=im.getexif().get(274)),replay=dict(path=str(replay),sha256=hashlib.sha256(replay.read_bytes()).hexdigest(),base='4d323e05',capture='001',present=0),geometry=dict(quad_order='top-left,bottom-left,bottom-right,top-right',quad=list(quad),method='Manually estimated active-screen corners, Pillow QUAD bilinear; rotate 90 degrees CCW',rectified_size=[1920,1080],mask_crop_at_320x180=[13,15,307,173],grid=[12,8],sensitivity='Translate all corners +/-12 source pixels; not a fitted feature correspondence'),measurements=records,limits=['Different exposure, camera response, JPEG, moire and approximate perspective prevent pixel-byte comparison.','No frame identifier, capture timestamp matching or matching scene landmarks establishes that photo is flip 001.','Green-dominant blocks support a shared visual symptom, not equivalence of zero Y/UV values or attribution to specific dispatches on console.','Only PC sentinel/readbacks establish the d09-d13 observations from T72.'])
(output/'comparison.json').write_text(json.dumps(result,indent=2))
print([(x['green_ratio'],round(x['photo_fraction'],3),round(x['replay_fraction'],3),round(x['grid_correlation'],3)) for x in records[:3]])
