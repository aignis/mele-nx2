from pathlib import Path
import json,hashlib,re

R=Path(__file__).resolve().parents[2];B=Path('/home/icasula/e3-t751-bink-multiframe/out/t751/candidate-run')
ref=(R/'out/t764/reference.yuv').read_bytes();assert len(ref)==6998400*4
receipt={}; rows=[]
for f in range(4):
 planes=[]
 for shader,w,h,c in [('53f1d333',2880,1620,1),('931fd64a',1440,810,2)]:
  files=[p for p in sorted(B.glob('*post-i*.txt')) if 'shader='+shader+' ' in p.read_text() and 'written=1' in p.read_text()]
  assert len(files)==5
  p=files[f+1].with_suffix('.gpu');b=p.read_bytes();receipt[str(p)]={'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
  planes.extend([b[i:w*h*c:c] for i in range(c)])
 offset=f*6998400
 for plane,(w,h) in enumerate([(2880,1620),(1440,810),(1440,810)]):
  n=w*h;a=ref[offset:offset+n];offset+=n
  for channel in ([0] if plane==0 else [1,2]):
   g=planes[channel];idx=[i for i,(v,z) in enumerate(zip(a,g)) if v!=z];first=None
   if idx:
    y,x=divmod(idx[0],w);first=dict(x=x,y=y,reference=a[idx[0]],gpu=g[idx[0]])
   rows.append(dict(frame=f+1,reference_plane='YUV'[plane],gpu_channel=['Y','C0','C1'][channel],different=len(idx),first=first))
result=dict(limits=['Not RAD validated; differences do not establish which decoder is correct.','GPU chroma U/V channel assignment unproven: report BOTH assignments; first mismatches persist in either assignment.','Skip initial filter dispatches pass0/pass1, use frame-final pass9/10,18/19,27/28,36/37.'],revision='555da86bb36c65228332a958f4cbd44e14a3359b',license='AGPL-3.0-or-later (bink2dec.c); external only',reference_sha256=hashlib.sha256(ref).hexdigest(),format='Native 8-bit full-range YUV420P; GPU Y + interleaved RG8 chroma; crop padding from 1632/816 to 1620/810, no value transform',rows=rows,receipts=receipt)
(R/'tests/t764/evidence').mkdir(exist_ok=True);(R/'tests/t764/evidence/comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(rows,indent=2))
