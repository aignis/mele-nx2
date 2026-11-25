
import struct,zlib
def decode(path):
 b=path.read_bytes();assert b[:8]==bytes([137,80,78,71,13,10,26,10]);pos=8;packed=b''
 while pos<len(b):
  n=struct.unpack_from('>I',b,pos)[0];tag=b[pos+4:pos+8];data=b[pos+8:pos+8+n];pos+=12+n
  if tag==b'IHDR':w,h,depth,color,comp,filt,interlace=struct.unpack('>IIBBBBB',data);assert depth==8 and color in [2,6] and not interlace;channels=4 if color==6 else 3
  if tag==b'IDAT':packed+=data
 raw=zlib.decompress(packed);stride=w*channels;previous=bytearray(stride);out=bytearray()
 for y in range(h):
  f=raw[y*(stride+1)];row=bytearray(raw[y*(stride+1)+1:(y+1)*(stride+1)])
  for i in range(stride):
   a=row[i-channels] if i>=channels else 0;b=previous[i];c=previous[i-channels] if i>=channels else 0
   if f==1:v=a
   elif f==2:v=b
   elif f==3:v=(a+b)//2
   elif f==4:
    p=a+b-c;pa=abs(p-a);pb=abs(p-b);pc=abs(p-c);v=a if pa<=pb and pa<=pc else b if pb<=pc else c
   else:assert f==0;v=0
   row[i]=(row[i]+v)&255
  if channels==4:out.extend(row)
  else:
   for i in range(0,len(row),3):out.extend(row[i:i+3]);out.append(255)
  previous=row
 return w,h,bytes(out)
def encode(w,h,rgba):
 def chunk(t,d):return struct.pack('>I',len(d))+t+d+struct.pack('>I',zlib.crc32(t+d)&0xffffffff)
 rows=b''.join(bytes([0])+rgba[y*w*4:(y+1)*w*4] for y in range(h))
 return bytes([137,80,78,71,13,10,26,10])+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b'')
