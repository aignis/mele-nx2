#!/usr/bin/env python3
"""Check upload identity, GPU table continuity and first corrupt Y production."""
from pathlib import Path
import json,hashlib,subprocess,struct,zlib
root=Path(__file__).resolve().parents[2];out=root/'out/t740';run=out/'run02'
refpresent=Path('/home/icasula/e2-t721-pc-runtime/out/t721/run-real-07/present-1.rgba')
assert (run/'present-1.rgba').read_bytes()==refpresent.read_bytes()
sha=lambda b:hashlib.sha256(b).hexdigest()
checks=[]
for name in ['t740-02-pre-b0-4f200980','t740-02-pre-b1-58a59b00','t740-03-pre-b0-4f200e00','t740-03-pre-b2-58a8f7c0','t740-03-pre-b3-5ae6c000']:
 a=(run/(name+'.guest')).read_bytes();b=(run/(name+'.gpu')).read_bytes();assert a==b
 checks.append(dict(name=name,bytes=len(a),different_bytes=0,sha256=sha(a)))
a=(run/'t740-02-post-b1-58a59b00.gpu').read_bytes();b=(run/'t740-03-pre-b1-58a59b00.gpu').read_bytes();assert a[:len(b)]==b
table_bytes=len(b);table_sha=sha(b)
for p in run.glob('t740-0[01]-pre-i*.guest'):
 a=p.read_bytes();b=p.with_suffix('.gpu').read_bytes();assert a==b and not any(a)
for n in [0,1]:
 for p in run.glob('t740-%02d-pre-i*.gpu'%n):assert p.read_bytes()==Path(str(p).replace('-pre-','-post-')).read_bytes()
before=run/'t740-03-pre-i0-583a0700.gpu';assert not any(before.read_bytes())
video=Path('/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/BioGame/Movies/GLO_Relay_LOAD.bik')
cmd=['/home/icasula/e3-t80-ffmpeg/ffmpeg','-v','info','-i',str(video),'-frames:v','1','-pix_fmt','yuv420p','-f','rawvideo',str(out/'ffmpeg-first.yuv')]
if not (out/'ffmpeg-first.yuv').exists():
 with (out/'ffmpeg.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
ref=(out/'ffmpeg-first.yuv').read_bytes()[:2880*1620];assert len(ref)==2880*1620
pngdir=Path('/mnt/v/masseffect/me1-sw2/out/png');pngdir.mkdir(parents=True,exist_ok=True)
chunk=lambda k,d:struct.pack('>I',len(d))+k+d+struct.pack('>I',zlib.crc32(k+d)&0xffffffff)
def png(name,raw):
 w,h=2880,1620
 (pngdir/name).write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+raw[y*w:(y+1)*w] for y in range(h))))+chunk(b'IEND',b''))
png('T740-reference-Y.png',ref);stages=[]
for n in [3,5,7]:
 p=next(run.glob('t740-%02d-post-i0*.gpu'%n));raw=p.read_bytes()[:len(ref)];png('T740-pass%d-Y.png'%n,raw)
 stages.append(dict(pass_index=n,metadata=p.with_suffix('.txt').read_text().strip(),sha256=sha(p.read_bytes()),mean_absolute_error_vs_independent_cpu=sum(abs(a-b) for a,b in zip(raw,ref))/len(ref)))
result=dict(status='PASS',present_sha256=sha(refpresent.read_bytes()),uploads=checks,table=dict(producer_pass=2,consumer_pass=3,matching_gpu_bytes=table_bytes,sha256=table_sha),reference=dict(command=cmd,video_sha256=sha(video.read_bytes()),decoder='Existing experimental Bink2 FFmpeg decoder; reference lacks in-loop deblocking, not a bit-exact oracle',y_sha256=sha(ref)),stages=stages,conclusion='First visible blocks appear at pass 3 (6fda3731), before deblocking passes 5/7. Checked guest uploads match GPU; table is GPU-produced by pass 2 and survives intact to pass 3. No divergence demonstrated in upload/presentation. Coefficient and table semantic validity remains unresolved; no production fix justified.',isa_attempts='gfx700 disassembly unsupported; gfx803 warns invalid encodings and is not a valid ISA oracle')
(out/'comparison.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
