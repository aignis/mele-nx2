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
 for name in ['before-cs-7cb68000.bin','sample-4-7c370000.bin','sample-5-7e440000.bin']:
  f=d/name
  if not f.exists():continue
  raw=f.read_bytes();out={}
  for roi,(x0,y0,x1,y1) in rois.items():
   vals=[]
   for y in range(y0,y1):
    for x in range(x0,x1):
     if '7e440000' in name:
      off=8*(int(y*272/1080)*482+int(x*482/1920));v=struct.unpack_from('<4H',raw,off);vals.append(tuple(c/65535 for c in v[:3]))
     else:vals.append(rgb(struct.unpack_from('<I',raw,4*(y*1920+x))[0]))
   out[roi]=[sum(v[c] for v in vals)/len(vals) for c in range(3)]
  r[sex][name]=out
 raw=(d/'present-0.rgba').read_bytes();rgba=bytearray(len(raw))
 for i in range(0,len(raw),4):rgba[i:i+4]=bytes([raw[i+2],raw[i+1],raw[i],255])
 def chunk(t,d):return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
 scan=b''.join(b'\0'+rgba[y*7680:(y+1)*7680] for y in range(1080))
 png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1920,1080,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(scan))+chunk(b'IEND',b'')
 (b/f't457-shepard-{sex}.png').write_bytes(png)
 r[sex]['present1_same']=(d/'present-1.rgba').read_bytes()==raw
 r[sex]['present2_rgb']=sorted(set((d/'present-2.rgba').read_bytes()[0::4]))
 root=b.parent/'t453'/sex
 r[sex]['initial_depth_equal']=sum((d/f'draw-{i:04d}-depth.bin').read_bytes()==(root/f'draw-{i:04d}-depth.bin').read_bytes() for i in range(8))
 print(sex,r[sex])
(b/'results.json').write_text(json.dumps(r,indent=2))
