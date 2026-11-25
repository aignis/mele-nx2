from pathlib import Path
import hashlib,json,sys
bank=Path(sys.argv[1]); stages=Path(sys.argv[2]);out=Path(sys.argv[3]);out.mkdir(exist_ok=True)
def sha(b):return hashlib.sha256(b).hexdigest()
w,h=2880,1620;n=w*h;fs=n*3//2
raw=(bank/'exact2.yuv').read_bytes();assert len(raw)==fs*2
assert raw==(bank/'first2.yuv').read_bytes()
f=raw[fs:];ref=[f[:n],f[n:n+n//4],f[n+n//4:]]
gy=(stages/'d16-image1-59906000.bin').read_bytes();uv=(stages/'d17-image1-59d81800.bin').read_bytes()
assert len(gy)==w*1632 and len(uv)==1440*816*2
# Captured conversion matrix: R=Y+1.402*C0; B=Y+1.772*C1.
# Thus GPU RG channels hold V,U, not U,V. Output uses conventional Y,U,V.
gpu=[gy[:n],uv[1:1440*810*2:2],uv[0:1440*810*2:2]]
def stats(a,b):
 d=[abs(x-y) for x,y in zip(a,b)];return dict(count=len(d),different=sum(x!=0 for x in d),max_abs=max(d),mean_abs=sum(d)/len(d),reference_range=[min(a),max(a)],gpu_range=[min(b),max(b)])
r={'dimensions':{'reference':[2880,1620],'gpu_Y':[2880,1632],'gpu_RG':[1440,816],'cropped_Y_rows':12,'cropped_RG_rows':6,'gpu_RG_order':'V,U'},'hashes':{'raw_two_frames':sha(raw),'d16':sha(gy),'d17':sha(uv)},'blocks':[]}
for group in [303,302]:
 bx=(group%90)*32;by=(group//90)*32;item={'group':group,'samples':{},'regions':{}}
 for k,c in enumerate('YUV'):
  stride=w if k==0 else w//2;scale=1 if k==0 else 2;x0=bx//scale;y0=by//scale;size=32//scale
  x=(bx+6)//scale;y=by//scale;i=y*stride+x
  cx=x0+size//2;cy=y0+size//2;ci=cy*stride+cx
  item['samples'][c]={'xy':[x,y],'reference':ref[k][i],'gpu':gpu[k][i],'center_xy':[cx,cy],'center_reference':ref[k][ci],'center_gpu':gpu[k][ci]}
  for label,pred in [('whole',lambda x,y:True),('macro_interior_margin4',lambda x,y:4<=x<size-4 and 4<=y<size-4),('subblock8_interior_margin3',lambda x,y:x%8 in (3,4) and y%8 in (3,4))]:
   ids=[(y0+y)*stride+x0+x for y in range(size) for x in range(size) if pred(x,y)]
   item['regions'].setdefault(label,{})[c]=stats([ref[k][i] for i in ids],[gpu[k][i] for i in ids])
 r['blocks'].append(item)
r['visible_frame_order_checks']={}
for label,chs in [('VU_correct',[gpu[1],gpu[2]]),('UV_swapped',[gpu[2],gpu[1]])]:
 r['visible_frame_order_checks'][label]=[stats(ref[k+1],chs[k]) for k in range(2)]
(out/'comparison.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r['blocks'],indent=2))
