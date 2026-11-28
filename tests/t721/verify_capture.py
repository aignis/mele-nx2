#!/usr/bin/env python3
"""Verify the existing Vulkan readback and losslessly encode its RGB bytes as PNG."""
import argparse,hashlib,json,struct,zlib
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('run',type=Path);p.add_argument('--png',type=Path);p.add_argument('--image',default=None);a=p.parse_args()
sha=lambda path:hashlib.file_digest(path.open('rb'),'sha256').hexdigest()
images=sorted(a.run.glob('present-*.ppm'));assert images,'No existing present readback'
ppm=a.run/a.image if a.image else images[0];meta=ppm.with_suffix('.json');rgba=ppm.with_suffix('.rgba');d=json.loads(meta.read_text())
magic,extent,maxval,rgb=ppm.read_bytes().split(b'\n',3);w,h=map(int,extent.split());assert magic==b'P6' and maxval==b'255'
assert (w,h)==(d['width'],d['height']) and len(rgb)==w*h*3
raw=rgba.read_bytes();assert len(raw)==d['bytes']==w*h*4
assert d['format'] in [37,43,44,50]
bgra=d['format'] in [44,50]
assert rgb[0::3]==raw[(2 if bgra else 0)::4] and rgb[1::3]==raw[1::4] and rgb[2::3]==raw[(0 if bgra else 2)::4]
log=(a.run/'qemu.log').read_text(errors='replace');assert 'T590_RENDERER_START rc=0 VC_MOCK=0' in log and 'T8B_NATIVE IMAGE='+ppm.name in log
result=dict(status='PASS',width=w,height=h,format=d['format'],guest=d['guest'],guest_size=d['guest_size'],rgba_matches_ppm=True,nonuniform=any(rgb[i:i+3]!=rgb[:3] for i in range(3,len(rgb),3)),readback_files={str(x):sha(x) for x in [ppm,rgba,meta]},command=json.loads((a.run/'command.json').read_text()),scope='Existing Vulkan image-to-buffer readback; pixel verification, no synthetic frame or semantic guest-state claim')
if a.png:
 def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data)&0xffffffff)
 pixels=b''.join(b'\0'+rgb[y*w*3:(y+1)*w*3] for y in range(h))
 image=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,2,0,0,0))+chunk(b'IDAT',zlib.compress(pixels))+chunk(b'IEND',b'')
 a.png.parent.mkdir(parents=True,exist_ok=True);a.png.write_bytes(image);result['png']=dict(path=str(a.png),sha256=sha(a.png),lossless=True)
(a.run/'capture-verification.json').write_text(json.dumps(result,indent=2))
print(json.dumps({k:result[k] for k in ['status','width','height','nonuniform']},indent=2))
