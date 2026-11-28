from pathlib import Path
import json,hashlib,re

R=Path(__file__).resolve().parents[2];B=Path('/home/icasula/e3-t751-bink-multiframe/out/t751/candidate-run')
ref=(R/'out/t764/reference.yuv').read_bytes();assert len(ref)==6998400*4
receipt={}; rows=[]
for f in range(4):
 planes=[]
 for shader,w,h,c in [('91e6c9d9',2880,1620,1),('93159b80',1440,810,2)]:
  files=[p for p in sorted(B.glob('*post-i*.txt')) if 'shader='+shader+' ' in p.read_text() and 'written=1' in p.read_text()]
  assert len(files)==10
  files=files[1::2]
  p=files[f].with_suffix('.gpu');b=p.read_bytes();receipt[str(p)]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
  planes.extend([b[i:w*h*c:c] for i in range(c)])
 offset=f*6998400
 for plane,(w,h) in enumerate([(2880,1620),(1440,810),(1440,810)]):
  n=w*h;a=ref[offset:offset+n];offset+=n
  for channel in [[0],[2],[1]][plane]:
   g=planes[channel];idx=[i for i,(v,z) in enumerate(zip(a,g)) if v!=z];first=None
   if idx:
    y,x=divmod(idx[0],w);first=dict(x=x,y=y,reference=a[idx[0]],gpu=g[idx[0]])
   rows.append(dict(frame=f+1,reference_plane='YUV'[plane],gpu_channel=['Y','C0','C1'][channel],different=len(idx),first=first))
result=dict(limits=['Not RAD validated; differences do not establish which decoder is correct.','T768 descriptor/consumer proof: GPU C0=V, C1=U; see tests/t768/evidence/diagnosis.json.','T768 correction: final filter dispatches are pass7/8,16/17,25/26,34/35; pass9/10 etc are NEXT frame motion reconstruction.'],revision='555da86bb36c65228332a958f4cbd44e14a3359b',license='AGPL-3.0-or-later (bink2dec.c); external only',reference_sha256=hashlib.sha256(ref).hexdigest(),format='Native 8-bit full-range YUV420P; GPU Y + interleaved RG8 chroma; crop padding from 1632/816 to 1620/810, no value transform',rows=rows,receipts=receipt)
(R/'tests/t764/evidence').mkdir(exist_ok=True);(R/'tests/t764/evidence/comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(rows,indent=2))
