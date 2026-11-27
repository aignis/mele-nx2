from pathlib import Path
import os,subprocess,json,re,hashlib,struct,zlib
bank=Path('/home/icasula/e1-t427-pc-bank/t498');results=[]
for variant in ['before','after']:
 for sex in ['male','female']:
  b=bank/variant;d=b/(sex+'-verified');d.mkdir(exist_ok=True);(d/'userdata').mkdir(exist_ok=True)
  e=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',LP_NUM_THREADS='1',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',XDG_DATA_HOME=str(d/'userdata'))
  with (d/'run.log').open('w') as f:p=subprocess.run(['xvfb-run','-a',str(b/'replay'),'/home/icasula/e3-t130-bank/renders/'+('selector-current' if sex=='male' else 'shepard-female')+'/manifest.json','0x56420000'],cwd=d,env=e,stdout=f,stderr=f,timeout=240)
  metrics=re.findall(r'T484 rt_reuploads=(\d+) bytes_hashed=(\d+) scan_ns=(\d+) frames=(\d+)',(d/'run.log').read_text());print(variant,sex,p.returncode,metrics,flush=True);assert p.returncode==0 and len(metrics)==1
  rt,n,ns,frames=map(int,metrics[0]);results.append(dict(variant=variant,sex=sex,rt_reuploads=rt,bytes_hashed_f=n/frames,scan_ms_f=ns/frames/1e6,frames=frames))
def rgb(raw):return b''.join(raw[i:i+3] for i in range(0,len(raw),4))
def chunk(kind,data):return struct.pack('>I',len(data))+kind+data+struct.pack('>I',zlib.crc32(kind+data))
for sex in ['male','female']:
 before=bank/'before'/(sex+'-verified');after=bank/'after'/(sex+'-verified')
 reference=Path('/home/icasula/e3-t409-shepard-pc/bank/t462')/sex
 for n in [0,1,2]:
  assert rgb((before/f'present-{n}.rgba').read_bytes())==rgb((after/f'present-{n}.rgba').read_bytes())
 reference_rgb=rgb((reference/'present-0.rgba').read_bytes());actual_rgb=rgb((after/'present-0.rgba').read_bytes());equal=actual_rgb==reference_rgb
 print(sex,'T462_RGB_IDENTICAL',equal,'different_bytes',sum(a!=b for a,b in zip(reference_rgb,actual_rgb)),flush=True)
 for row in results:
  if row['sex']==sex:row['t462_rgb_identical']=equal
 raw=(after/'present-0.rgba').read_bytes();assert len(raw)==1920*1080*4
 rgba=bytearray(raw)
 for i in range(0,len(raw),4):rgba[i:i+4]=bytes([raw[i+2],raw[i+1],raw[i],255])
 data=b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',1920,1080,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(b''.join(b'\0'+rgba[y*7680:(y+1)*7680] for y in range(1080))))+chunk(b'IEND',b'')
 path=bank/f't498-shepard-{sex}.png';path.write_bytes(data);print(path,hashlib.sha256(data).hexdigest(),flush=True)
(bank/'replay-results.json').write_text(json.dumps(results,indent=2))
