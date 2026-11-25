
from pathlib import Path
import sys,json,hashlib,re,shutil
import pngio
root=Path(sys.argv[1]);repo=Path(__file__).resolve().parents[2];out=Path(__file__).parent/'results';out.mkdir(exist_ok=True)
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def compare(a,b):
 assert len(a)==len(b)
 return dict(changed_pixels=sum(a[i:i+4]!=b[i:i+4] for i in range(0,len(a),4)),changed_bytes=sum(x!=y for x,y in zip(a,b)),max_channel_delta=max(abs(x-y) for x,y in zip(a,b)))
w,h,photo=pngio.decode(root/'console-09.png');assert (w,h)==(1920,1080)
_,_,replay=pngio.decode(root/'stages-001/present-0.png')
assert photo==replay
comparisons=dict(provided_09_image_vs_001=compare(photo,replay),controls={})
for frame in ['001','1686']:
 reference=Path('/home/icasula/e3-t62-bank-20261125c/09-'+frame+'/present-0.rgba').read_bytes()
 for variant in ['stages','sentinel']:
  actual=(root/(variant+'-'+frame)/'present-0.rgba').read_bytes();v=compare(actual,reference)
  if frame=='001':assert v['changed_bytes']==0
  else:assert v['changed_pixels']<=40 and v['max_channel_delta']<=1
  comparisons['controls'][variant+'-'+frame]=v
rois=[(708,64),(1688,192),(88,388),(300,580),(300,772)]
phases=[(3,4),(7,8),(9,10),(12,13),(16,17)]
table=[]
for variant in ['stages','sentinel']:
 for dy,du in phases:
  ya=0x583a0700 if dy<9 else 0x59906000;ua=0x5881bf00 if du<9 else 0x59d81800
  yfile=next((root/(variant+'-001')).glob('d%02d-image*-%x.bin'%(dy,ya)));uvfile=next((root/(variant+'-001')).glob('d%02d-image*-%x.bin'%(du,ua)))
  y=yfile.read_bytes();uv=uvfile.read_bytes();values=[]
  for xx,yy in rois:
   tuples=[]
   for oy in range(yy,yy+8):
    for ox in range(xx,xx+8):
     sx=int((ox+.5)*1.5);sy=int((oy+.5)*1.5);i=(sy//2*1440+sx//2)*2
     tuples.append([y[sy*2880+sx],uv[i],uv[i+1]])
   assert all(photo[(oy*w+ox)*4:(oy*w+ox)*4+4]==bytes([0,135,0,255]) for oy in range(yy,yy+8) for ox in range(xx,xx+8))
   expected=[17,17,17] if variant=='sentinel' and dy==9 else [0,0,0]
   if dy>=9:assert all(t==expected for t in tuples)
   else:assert not any(t==[0,0,0] for t in tuples)
   values.append(dict(output_xy=[xx,yy],output_size=[8,8],source_scale=1.5,nearest_sample_projection='floor((output+.5)*1.5); UV subsampled by 2; verified at these ROIs, not a replacement for the captured sampler',triples=tuples))
  table.append(dict(variant=variant,y_dispatch=dy,uv_dispatch=du,y_guest=hex(ya),uv_guest=hex(ua),y_sha256=sha(yfile),uv_sha256=sha(uvfile),regions=values))
stage_files=[]
for p in sorted((root/'stages-001').glob('d*.bin')):
 b=p.read_bytes();stage_files.append(dict(file=p.name,bytes=len(b),zeros=b.count(0),min=min(b),max=max(b),sha256=sha(p)))
(out/'comparisons.json').write_text(json.dumps(comparisons,indent=2))
(out/'roi-stage-values.json').write_text(json.dumps(table,indent=2))
(out/'stage-identities.json').write_text(json.dumps(stage_files,indent=2))
for name in ['commands.json','sentinel-commands.json']:shutil.copy2(root/name,out/name)
shutil.copy2(root/'console-09.png',out/'provided-09.png')
shutil.copy2(root/'stages-001/present-0.png',out/'001-first-present.png')
shutil.copy2(root/'stages-1686/present-0.png',out/'1686-control.png')
for variant in ['stages','sentinel']:
 t=(root/(variant+'-001.log')).read_text(errors='replace')
 (out/(variant+'-trace.log')).write_text('\n'.join(l for l in t.splitlines() if any(x in l for x in ['T72_DISPATCH','T72_SENTINEL','BINK_DUMP']))+'\n')
# Plain byte views, no contrast enhancement. Same full allocation dimensions.
for dispatch,address,width,height,channels in [(7,0x583a0700,2880,1632,1),(8,0x5881bf00,1440,816,2),(9,0x59906000,2880,1632,1),(10,0x59d81800,1440,816,2),(12,0x59906000,2880,1632,1),(13,0x59d81800,1440,816,2)]:
 p=next((root/'stages-001').glob('d%02d-image*-%x.bin'%(dispatch,address)));b=p.read_bytes()
 rgba=bytearray()
 for i in range(0,len(b),channels):
  v=b[i];rgba.extend((v,v,v,255))
 (out/('d%02d-plane-channel0.png'%dispatch)).write_bytes(pngio.encode(width,height,rgba))
# Exact output crops and source-byte plane crops for the selected green blocks.
for i,(x,y) in enumerate(rois):
 b=b''.join(photo[(yy*w+x)*4:(yy*w+x+8)*4] for yy in range(y,y+8))
 (out/('green-roi-'+str(i)+'.png')).write_bytes(pngio.encode(8,8,b))
source=[p for p in Path(__file__).parent.glob('*.py')]
identity=dict(base='4d323e0501fa5985a08333b0a0f3d15590f04826',prior_bank_commit='9e3e757c491715a7a90fd96fa5b7578c10f65589',root=str(root),provided_image=dict(path='/mnt/v/masseffect/me1-sw2/out/t62-nave-09.png',sha256=sha(root/'console-09.png'),prior_t62_png_sha256=sha(Path('/home/icasula/e3-t62-bank-20261125c/09-001/present-0.png')),provenance='Same PNG file and SHA-256 as the prior T62 PC replay; not an independent console capture oracle.'),binaries={p.name:sha(p) for p in [root/'stages-replay',root/'sentinel-replay']},generated_sources={p.name:sha(p) for p in [root/'stages-rasterizer.cpp',root/'sentinel-rasterizer.cpp']},bank_sources={str(p.relative_to(repo)):sha(p) for p in source},capture=dict(path='/home/icasula/e3-t5-f952-20261123/capture/generic-flip_001.me1cap',sha256='72ae200eeb4966901f6dba6cc060b5ab3a58713150ba1918e644bbad0d041e90'),scope='Diagnostic video_core readbacks and sentinel only. No production fix, NRO, new gameplay or expected PS4 plane reference.')
(out/'identity.json').write_text(json.dumps(identity,indent=2))
(out/'hashes.json').write_text(json.dumps({p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='hashes.json'},indent=2))
print('T72_ANALYSIS_PASS exact_photo=1 ship_bytes_equal=1 menu_within_rounding_control=1 rois=5 phases=5 variants=2')
