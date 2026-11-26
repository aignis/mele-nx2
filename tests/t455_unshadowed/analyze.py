from pathlib import Path
import struct,math,json,zlib,collections
b=Path(__file__).resolve().parent
rois={'face':(1510,210,1570,285),'armor':(1430,360,1630,550),'hair':(1490,140,1560,175)}
def uf(x,m):
 e=x>>m;v=x&((1<<m)-1)
 return math.ldexp(v,1-15-m) if e==0 else math.ldexp(1+v/(1<<m),e-15) if e<31 else float('nan')
def rgb(v):return (uf(v&2047,6),uf((v>>11)&2047,6),uf(v>>22,5))
def srgb(x):
 x=x/255
 return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
r={}
for sex in ['male','female']:
 d=b/sex;r[sex]={}
 for variant,root in [('probe',d),('control',b.parent/'t453'/sex)]:
  rr={}
  for i in range(35,41):
   raw=(root/f'draw-{i:04d}-rt0.bin').read_bytes();out={}
   for name,(x0,y0,x1,y1) in rois.items():
    vals=[rgb(struct.unpack_from('<I',raw,4*(y*1920+x))[0]) for y in range(y0,y1) for x in range(x0,x1)]
    out[name]={'pixels':len(vals),'rgb_linear_mean':[sum(v[c] for v in vals)/len(vals) for c in range(3)],'rgb_linear_max':[max(v[c] for v in vals) for c in range(3)]}
   rr[str(i)]=out
  raw=(root/'present-0.rgba').read_bytes();out={}
  for name,(x0,y0,x1,y1) in rois.items():
   vals=[tuple(srgb(raw[4*(y*1920+x)+c]) for c in [2,1,0]) for y in range(y0,y1) for x in range(x0,x1)]
   out[name]={'rgb_linear_mean':[sum(v[c] for v in vals)/len(vals) for c in range(3)]}
  rr['present0']=out;r[sex][variant]=rr
 raw=(d/'present-0.rgba').read_bytes();rgba=bytearray(len(raw))
 for i in range(0,len(raw),4):
  a=raw[i+3];rgba[i:i+4]=bytes([raw[i+2],raw[i+1],raw[i],255])
 def chunk(t,d):return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
 scan=b''.join(b'\0'+rgba[y*7680:(y+1)*7680] for y in range(1080))
 png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1920,1080,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b'')
 (b/f't455-unshadowed-{sex}.png').write_bytes(png)
 r[sex]['unshadow_log']=[x for x in (d/'run.log').read_text(errors='replace').splitlines() if 'T455_UNSHADOW' in x]
(b/'results.json').write_text(json.dumps(r,indent=2))
for sex in r:
 print(sex,r[sex]['unshadow_log'])
 for variant in ['control','probe']:
  print(variant, 'draw40',r[sex][variant]['40'],'present',r[sex][variant]['present0'])
