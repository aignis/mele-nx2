from pathlib import Path
import json,struct,hashlib,os,subprocess,sys
bank=Path(os.environ.get('T130_BANK','/home/icasula/e3-t130-bank'));cap=Path(sys.argv[1]);label=sys.argv[2];assert label.replace('-','').isalnum()
out=bank/'renders'/label;out.mkdir(parents=True,exist_ok=True);(out/'user-data').mkdir(exist_ok=True)
f=cap.open('rb');h=struct.unpack('<6I',f.read(24));assert h[:3]==(0x4631454d,0x454d4152,1);subs=[struct.unpack('<4Q',f.read(32)) for _ in range(h[3])];ranges=[]
for _ in range(h[4]):
 a,n=struct.unpack('<2Q',f.read(16));assert f.tell()+n<=cap.stat().st_size;ranges.append(dict(guest=a,size=n,file_offset=f.tell()));f.seek(n,1)
colors=[]
for ad,sz,_,_ in subs:
 rr=next(x for x in ranges if x['guest']<=ad and ad+sz<=x['guest']+x['size']);f.seek(rr['file_offset']+ad-rr['guest']);b=struct.unpack('<'+'I'*(sz//4),f.read(sz));i=0
 while i<len(b):
  hh=b[i]
  if hh>>30==2:i+=1;continue
  assert hh>>30==3;count=((hh>>16)&16383)+1;op=(hh>>8)&255;body=b[i+1:i+1+count]
  if op==0x69 and (body[0]&65535)<=0x318<(body[0]&65535)+len(body)-1:colors.append(body[1+0x318-(body[0]&65535)]<<8)
  i+=count+1
assert colors,'No final CB_COLOR0_BASE; inspect nested PM4 before rendering'
flip=int(cap.stem.split('_')[1]);lines=(bank/'qemu.log').read_text(errors='replace').splitlines();tags=[dict(x.split('=',1) for x in l.split()[1:]) for l in lines if l.startswith('T130_PRESENT ')];actual=min(tags,key=lambda x:abs(int(x['flip'])-flip));presented=int(actual['target'],16);target=colors[-1];m=json.loads(Path('/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json').read_text());m.update(capture=str(cap),sha256=hashlib.file_digest(cap.open('rb'),'sha256').hexdigest(),bytes=cap.stat().st_size,submits=[dict(zip(['dcb','dcb_bytes','ccb','ccb_bytes'],x)) for x in subs],ranges=ranges,original_capture=str(cap));m['presentation'].update(address=target,flip=int(cap.stem.split('_')[1]),width=int(actual['width']),height=int(actual['height']),pitch=int(actual['pitch']),pixel_format=int(actual['format']),source='Final captured PM4 draw target; registered VideoOut attributes from same-session tagged flip '+actual['flip']+'; this is a draw replay, not live guest presentation');manifest=out/'manifest.json';manifest.write_text(json.dumps(m,indent=2));env=dict(os.environ,VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(out/'user-data'))
with (out/'replay.log').open('w') as log:r=subprocess.run(['/usr/bin/xvfb-run','-a','/home/icasula/e3-t106-final/replay',str(manifest),hex(target)],cwd=out,env=env,stdout=log,stderr=log,timeout=240)
assert r.returncode==0;png=bank/'png';png.mkdir(exist_ok=True);import shutil;shutil.copy2(out/'present-0.png',png/(label+'.png'));print(png/(label+'.png'))
