
from pathlib import Path
import struct,zlib
import json,hashlib,subprocess,sys,shutil,re
root=Path(sys.argv[1]);repo=Path(__file__).resolve().parents[2];out=Path(__file__).parent/'results';out.mkdir(exist_ok=True)
def gray_png(data,width,height,path):
 def chunk(tag,payload):return struct.pack('>I',len(payload))+tag+payload+struct.pack('>I',zlib.crc32(tag+payload)&0xffffffff)
 rows=b''.join(bytes([0])+data[y*width:(y+1)*width] for y in range(height))
 path.write_bytes(bytes([137,80,78,71,13,10,26,10])+chunk(b'IHDR',struct.pack('>IIBBBBB',width,height,8,0,0,0,0))+chunk(b'IDAT',zlib.compress(rows))+chunk(b'IEND',b''))
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def diff(a,b):
 assert len(a)==len(b)
 return dict(changed_bytes=sum(x!=y for x,y in zip(a,b)),changed_pixels=sum(a[i:i+4]!=b[i:i+4] for i in range(0,len(a),4)),max_channel_delta=max(abs(x-y) for x,y in zip(a,b)))
records=[]
for frame,target in [('001','0x55c20000'),('1686','0x56420000')]:
 ref=(root/('09-'+frame)/'present-0.rgba').read_bytes()
 for variant in ['09','f952','trace','legacy-mask','raw-write-invalidation']+(['planes','planes-legacy-mask'] if frame=='001' else []):
  d=root/(variant+'-'+frame);a=(d/'present-0.rgba').read_bytes();delta=diff(a,ref)
  if frame=='001':assert delta['changed_bytes']==0
  else:assert delta['changed_pixels']<=40 and delta['max_channel_delta']<=1
  record=dict(frame=frame,variant=variant,target=target,present_index=0,width=1920,height=1080,raw_format='VK_FORMAT_B8G8R8A8_SRGB (50)',sha256=sha(d/'present-0.rgba'),difference_from_09=delta)
  records.append(record)
  if variant in ['09','f952']:shutil.copy2(d/'present-0.png',out/(variant+'-'+frame+'.png'))
for name in ['commands.json','replays.json','trace-commands.json','plane-commands.json','raw-invalidation-commands.json']:
 shutil.copy2(root/name,out/name)
planes=[]
for name,address,width,height,channels in [('y','0x59906000',2880,1632,1),('uv','0x59d81800',1440,816,2)]:
 a=(root/'planes-001'/('t62-'+name+'.bin')).read_bytes();b=(root/'planes-legacy-mask-001'/('t62-'+name+'.bin')).read_bytes()
 assert a==b
 planes.append(dict(name=name,guest=address,width=width,height=height,channels=channels,bytes=len(a),sha256=hashlib.sha256(a).hexdigest(),changed_bytes_legacy_mask=0,zeros=a.count(0)))
 if channels==1:gray_png(a,width,height,out/'plane-y.png')
 else:
  for c in range(2):gray_png(a[c::2],width,height,out/('plane-uv-'+str(c)+'.png'))
(out/'comparisons.json').write_text(json.dumps(dict(first_present=records,planes=planes,scope='Byte comparisons, no normalization or scene substitution; no correctly colored same-shot oracle yet.'),indent=2))
trace=(root/'trace-001.log').read_text();lines=[x for x in trace.splitlines() if 'T62_BIND' in x]
assert len(lines)==30 and sum('force=1' in x for x in lines)==16
(out/'ship-resource-trace.log').write_text('\n'.join(lines)+'\n')
for variant in ['09','f952']:
 for frame in ['001','1686']:
  d=root/(variant+'-'+frame)
  lines=(d/'stdout.log').read_text(errors='replace').splitlines()+(d/'stderr.log').read_text(errors='replace').splitlines()
  (out/(variant+'-'+frame+'.log')).write_text('\n'.join(l for l in lines if '__unw_add_dynamic_fde' not in l)+'\n')
for name in ['planes-001','planes-legacy-mask-001']:
 (out/(name+'.log')).write_text('\n'.join(l for l in (root/(name+'.log')).read_text().splitlines() if 'BINK_DUMP' in l or 'T62_BIND' in l)+'\n')
base=Path('/home/icasula/e3-t5-f952-20261123')
caps=[]
for frame in ['001','1686']:
 m=base/('generic-'+frame+'-v1/manifest.json');v=json.loads(m.read_text());capture=Path(v['capture']);assert sha(capture)==v['sha256']
 caps.append(dict(frame=frame,manifest=str(m),manifest_sha256=sha(m),capture=str(capture),capture_sha256=v['sha256'],bytes=capture.stat().st_size,presentation=v['presentation']))
seed_results=[]
a=(root/'09-001/present-0.rgba').read_bytes()
for seed in [0,128]:
 d=root/('reference-seed-'+str(seed))
 seed_results.append(dict(seed=seed,addresses=['0x56e3ae00','0x572b6600'],bytes=[4700160,2350080],difference_from_09=diff(a,(d/'present-0.rgba').read_bytes()),output_sha256=sha(d/'present-0.rgba')))
 assert seed_results[-1]['difference_from_09']['changed_bytes']==0
(out/'reference-probe.json').write_text(json.dumps(dict(results=seed_results,conclusion='No output dependence on the tested reference-plane initialization observed; initial zeros alone do not prove a missing temporal dependency.'),indent=2))
shutil.copy2(root/'reference-probe-commands.json',out/'reference-probe-commands.json')
prior=repo/'docs/reports/t8b-force-general-shaderwrite-20261124/verification.json';shutil.copy2(prior,out/'prior-force-general-verification.json')
source_paths=list((repo/'tests/t62_ship_color').glob('*.py'))+[repo/'scripts/t8_prepare_overlay.py',repo/'scripts/t8_dirty_overlay.py',repo/'renderer/switch_videocore/abi/backend.cpp']
identity=dict(base=subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip(),root=str(root),captures=caps,source_hashes={str(p.relative_to(repo)):sha(p) for p in source_paths},binaries={str(p.relative_to(root)):sha(p) for p in [root/'native/replay-09',*root.glob('replay-*')]},upstream_binary=dict(path='/home/icasula/e3-t8b-nodrain-native-20261123/native-replay',sha256=sha(Path('/home/icasula/e3-t8b-nodrain-native-20261123/native-replay'))),upstream_base='f952ac205b8b31f52e47c37a15e0b22b9558f2aa',local_upstream_ref=subprocess.check_output(['git','-C',str(base/'upstream'),'rev-parse','origin/main'],text=True).strip(),generated_hashes={str(p.relative_to(root)):sha(p) for p in (root/'src/video_core').rglob('*.cpp')},compiler=subprocess.check_output(['/usr/bin/clang++-19','--version'],text=True))
(out/'identity.json').write_text(json.dumps(identity,indent=2))
(out/'hashes.json').write_text(json.dumps({p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file() and p.name!='hashes.json'},indent=2))
print('T62_EVIDENCE',len(records),'renders,',len(planes),'planes,',30,'bindings')
