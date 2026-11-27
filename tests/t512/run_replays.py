from pathlib import Path
import os,subprocess,json,re,hashlib,struct,zlib
bank=Path('/home/icasula/e1-t427-pc-bank/t512');results=[]
import sys
assert len(sys.argv)==1 or sys.argv[1] in ['after','--compare']
for variant in ([] if '--compare' in sys.argv else ([sys.argv[1]] if len(sys.argv)>1 else ['after'])):
 for sex in ['male','female']:
  b=bank/variant;d=b/(sex+'-verified');d.mkdir(exist_ok=True);(d/'userdata').mkdir(exist_ok=True)
  e=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',VK_INSTANCE_LAYERS='VK_LAYER_KHRONOS_validation',VK_LAYER_PATH='/home/icasula/e3-t507-tools/root/usr/share/vulkan/explicit_layer.d',LD_LIBRARY_PATH='/home/icasula/e3-t507-tools/root/usr/lib/x86_64-linux-gnu',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(d/'userdata'))
  with (d/'run.log').open('w') as f:p=subprocess.run(['xvfb-run','-a',str(b/'replay'),'/home/icasula/e3-t130-bank/renders/'+('selector-current' if sex=='male' else 'shepard-female')+'/manifest.json','0x56420000'],cwd=d,env=e,stdout=f,stderr=f,timeout=240)
  metrics=re.findall(r'T484 rt_reuploads=(\d+) bytes_hashed=(\d+) scan_ns=(\d+) frames=(\d+)',(d/'run.log').read_text());print(variant,sex,p.returncode,metrics,flush=True);assert p.returncode==0 and len(metrics)==1
  rt,n,ns,frames=map(int,metrics[0]);results.append(dict(variant=variant,sex=sex,rt_reuploads=rt,bytes_hashed_f=n/frames,scan_ms_f=ns/frames/1e6,frames=frames))
if len(sys.argv)>1 and '--compare' not in sys.argv: sys.exit(0)
def rgb(raw):return b''.join(raw[i:i+3] for i in range(0,len(raw),4))
def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
from collections import Counter
for variant in ['before','after']:
 for sex in ['male','female']:
  text=(bank/variant/(sex+'-verified')/'run.log').read_text()
  assert 'Attached debugging tool: Khronos Validation Layer' in text
  rt,n,ns,frames=map(int,re.findall(r'T484 rt_reuploads=(\d+) bytes_hashed=(\d+) scan_ns=(\d+) frames=(\d+)',text)[0])
  results.append(dict(variant=variant,sex=sex,rt_reuploads=rt,bytes_hashed_f=n/frames,scan_ms_f=ns/frames/1e6,frames=frames))
validation={}
for sex in ['male','female']:
 counts={v:Counter(re.findall(r'Validation Error: \[ (VUID-[^\] ]+)',(bank/v/(sex+'-verified')/'run.log').read_text())) for v in ['before','after']}
 assert not (counts['after']-counts['before']),counts
 validation[sex]={k:dict(v) for k,v in counts.items()}
 print(sex,'validation_new',dict(counts['after']-counts['before']),flush=True)
(bank/'validation-results.json').write_text(json.dumps(validation,indent=2))
for sex in ['male','female']:
 before=bank/'before'/(sex+'-verified');after=bank/'after'/(sex+'-verified')
 reference=before
 for n in [0,1,2]:
  a=rgb((before/f'present-{n}.rgba').read_bytes());b=rgb((after/f'present-{n}.rgba').read_bytes());print(sex,n,'diff_rgb_bytes',sum(x!=y for x,y in zip(a,b)),flush=True);assert len(a)==len(b) and a==b
 reference_rgb=rgb((reference/'present-0.rgba').read_bytes());actual_rgb=rgb((after/'present-0.rgba').read_bytes());equal=actual_rgb==reference_rgb
 print(sex,'T507_RGB_IDENTICAL',equal,'different_bytes',sum(a!=b for a,b in zip(reference_rgb,actual_rgb)),flush=True)
 for row in results:
  if row['sex']==sex:row['t507_rgb_identical']=equal
 raw=(after/'present-0.rgba').read_bytes();assert len(raw)==1920*1080*4
 rgba=bytearray(raw)
 for i in range(0,len(raw),4):rgba[i:i+4]=bytes([raw[i+2],raw[i+1],raw[i],255])
 data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1920,1080,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+rgba[y*7680:(y+1)*7680] for y in range(1080))))+chunk(b'IEND',b'')
 path=bank/f't512-shepard-{sex}.png';path.write_bytes(data);print(path,hashlib.sha256(data).hexdigest(),flush=True)
(bank/'replay-results.json').write_text(json.dumps(results,indent=2))
