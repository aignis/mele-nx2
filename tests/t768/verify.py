from pathlib import Path
import json,struct,mmap,hashlib,subprocess,sys
R=Path(__file__).resolve().parents[2];D=R/'tests/t768/evidence';B=Path('/home/icasula/e3-t751-bink-multiframe/out/t751/candidate-run')
# Actual captured PS user-data -> SRT -> chroma image and conversion matrix.
M=Path('/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json');j=json.loads(M.read_text())
with open(j['capture'],'rb') as f:
 m=mmap.mmap(f.fileno(),0,access=mmap.ACCESS_READ)
 def read(a,n):
  z=next(z for z in j['ranges'] if z['guest']<=a and a+n<=z['guest']+z['size']);q=z['file_offset']+a-z['guest'];return m[q:q+n]
 d=j['submits'][0];b=read(d['dcb'],d['dcb_bytes']);w=struct.unpack('<%dI'%(len(b)//4),b);i=0;regs={};draws=[]
 while i<len(w):
  h=w[i];assert h>>30==3;n=((h>>16)&16383)+1;op=(h>>8)&255;v=w[i+1:i+1+n]
  if op==0x76:
   for k,x in enumerate(v[1:]):regs[0x2c00+v[0]+k]=x
  if op in [0x2d,0x27,0x22]:draws.append((i,dict(regs)))
  i+=1+n
 assert len(draws)==1
 _,regs=draws[0];a=regs[0x2c18]|(regs[0x2c19]<<32);table=struct.unpack('<16I',read(a,64));matrixaddr=table[12]|((table[13]&65535)<<32);matrix=struct.unpack('<20f',read(matrixaddr,80))
 assert table[0]<<8==0x59d81800
 # Identity R/G swizzle: component selection 4,5. C0 feeds first matrix vector.
 assert [table[3]>>k&7 for k in [0,3]]==[4,5]
 assert abs(matrix[0]-1.402)<1e-6 and matrix[2]==0 and matrix[4]==0 and abs(matrix[6]-1.772)<1e-6
 uv=dict(capture=j['capture'],capture_sha256=j['sha256'],dcb_draw_dword=draws[0][0],PS_program=hex(regs[0x2c08]<<8),PS_SRT=hex(a),SRT_dwords=list(map(hex,table)),chroma_address=hex(table[0]<<8),matrix_address=hex(matrixaddr),matrix=matrix,consumer='47b697ae native SPIR-V: sample fs_img16 .x (%91) multiplies matrix[0..2], .y (%92) matrix[4..6]; Y multiplies matrix[12..14]. First vector red1.402/green-.714/blue0 is V; second red0/green-.344/blue1.772 is U. Output component order B,G,R matches B8G8R8 target.',order=['V','U'],scope='Actual preserved generic-flip_001 Bink consumer; same shader and chroma descriptor address as second frame in T751. No error-minimizing assignment.')
subprocess.run([sys.executable,str(R/'tests/t764/compare.py')],check=True,stdout=subprocess.DEVNULL)
external=json.loads((D/'external.json').read_text());trace=external['trace'];stages=[x for x in trace if any(' '+t+' ' in x for t in ['pre_smooth','post_smooth','post_deblock'])]
assert len(stages)>=12
assert all('Y47=6 ' in x for x in stages[:3])
coeff=list(map(int,next(x for x in trace if x.startswith('T768 coeff')).split()[2:]));assert coeff==[384]+[0]*63
receipts={}
def pixel(name,x,y,w,c=1):
 p=B/name;b=p.read_bytes();receipts[name]=hashlib.sha256(b).hexdigest();return list(b[(y*w+x)*c:(y*w+x+1)*c])
y47={name:pixel(name,47,0,2880)[0] for name in ['t740-03-post-i0-583a0700.gpu','t740-05-post-i1-583a0700.gpu','t740-07-post-i1-583a0700.gpu','t740-09-post-i1-59906000.gpu']};assert list(y47.values())==[6,6,6,5]
chroma={name:pixel(name,240,0,1440,2) for name in ['t740-08-post-i1-5881bf00.gpu','t740-10-post-i1-59d81800.gpu','t740-13-post-i0-59d81800.gpu','t740-17-post-i1-59d81800.gpu']};assert list(chroma.values())==[[128,128],[0,0],[64,64],[64,64]]
y4={name:pixel(name,1464,32,2880)[0] for name in ['t740-27-post-i1-583a0700.gpu','t740-30-post-i0-583a0700.gpu','t740-34-post-i1-583a0700.gpu']};assert set(y4.values())=={255}
comparison=json.loads((R/'tests/t764/evidence/comparison.json').read_text());assert [x['different'] for x in comparison['rows'] if x['reference_plane']=='Y']==[0,0,0,609311]
result=dict(correction='T764 misidentified 53f1d333/931fd64a motion reconstruction for NEXT frame as final filtered output. Invalidated prior first Y47 difference and mismatch counts.',uv_proof=uv,Y47=dict(GPU=y47,external_stages=stages[:3],coefficients=coeff,rounding='DC384; first IDCT pass all384, second unshifted384; arithmetic >>6 gives6, clipping6. GPU captured6; filters preserve6. There is no divergent rounding at this position.'),first_real_difference=dict(frame=2,plane='U and V',x=240,y=0,GPU_stages=chroma,external_pre_post=stages[3:6],motion_observations=[x for x in trace if x.startswith(('T768 motion','T768 skip'))],conclusion='First mismatching frame2 macroblock is SKIP in external decoder: zero-vector copy gives128 in both planes. GPU pass10 motion output0 then pass13 chroma reconstruction64, preserved by final filters, versus external128 throughout. Divergence is in the motion/reconstruction sequence, before final filters; exact GPU instruction not localized. No new GPU capture or normative verdict.'),first_luma_difference=dict(frame=4,x=1464,y=32,GPU_stages=y4,external_stages=stages[9:12],conclusion='GPU255 already at motion output pass27, preserved through residual/final filter; external14 before and after final filters. Exact first divergent operation within motion path not localized.'),LDS_scope='T748/T751 candidate fixes observed luma block32 DC synchronization (all16 DC, identical input bytes, deterministic repeated readbacks; historical controls executed). Luma final frames1..3 now exactly matches independent external decoder. Does not prove all LDS paths or codec correctness; chroma frame2 and luma frame4 differences remain, neither assigned to LDS without targeted evidence.',receipts=receipts)
(D/'diagnosis.json').write_text(json.dumps(result,indent=2));print('PASS: corrected frame selection, descriptor U/V proof, exact stage observations; decoder differences remain.')
