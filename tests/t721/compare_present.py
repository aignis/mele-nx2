#!/usr/bin/env python3
"""Compare independent T721 reproduction with its RT before/after VideoOut copy."""
from pathlib import Path
import hashlib,json,struct,zlib
r=Path(__file__).resolve().parents[2]/'out/t721'
ref=Path('/home/icasula/e2-t721-pc-runtime/out/t721/run-real-07/present-1.rgba')
paths=[ref,r/'diagnostic-02/present-1.rgba',r/'exact-copy-02/before-copy-2.rgba',r/'exact-copy-02/present-3.rgba']
expected=ref.read_bytes();rows=[]
for p in paths:
 raw=p.read_bytes();assert len(raw)==len(expected)==8294400
 row=dict(path=str(p),sha256=hashlib.sha256(raw).hexdigest(),different_bytes=sum(a!=b for a,b in zip(raw,expected)));rows.append(row)
assert all(x['different_bytes']==0 for x in rows)
assert 'T721_SAMPLED guest=583a0700 id=1 uid=2 format=13 bits=8 w=2880 h=1632 flags=88' in (r/'sampled-y-02/qemu.log').read_text()
y=r/'sampled-y-02/sampled-y-1.pgm'
magic,extent,maxval,raw=y.read_bytes().split(b'\n',3);w,h=map(int,extent.split());assert magic==b'P5' and maxval==b'255' and len(raw)==w*h and (w,h)==(2880,1632)
for name in ['before-copy-2.rgba','present-3.rgba']:assert (r/'sampled-y-02'/name).read_bytes()==expected
chunk=lambda k,d:struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
png=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+raw[y*w:(y+1)*w] for y in range(h))))+chunk(b'IEND',b'')
Path('/mnt/v/masseffect/me1-sw2/out/png/T721-E3-sampled-Y-raw.png').write_bytes(png)
result=dict(sampled_y=dict(guest='0x583a0700',width=w,height=h,sha256=hashlib.sha256(raw).hexdigest(),image_id=1,uid=2,flags=88,observed_blocks=True),discarded='sampled-y-01 uses invalid integer-to-normalized blit and is not evidence',status='PASS' ,images=rows,scope='Blocks already exist in GPU-written Bink Y image before final PS draw; raw R8 image-to-buffer copy; no UpdateImage; no upload. Does not yet distinguish Bink compute translation, tiling or coherence during production.',native_replay='prior-bink-replay: blocks reproduced but extra pixel differences; not an exact oracle')
(r/'comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
