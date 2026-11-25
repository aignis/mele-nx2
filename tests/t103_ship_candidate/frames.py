from pathlib import Path
import subprocess,os,sys,time,hashlib,struct,json,shutil
bank=Path(sys.argv[1]);bank.mkdir(exist_ok=True);src=Path(__file__).resolve().parent;repo=src.parents[1];template=json.loads(Path('/home/icasula/e3-t5-f952-20261123/generic-001-v1/manifest.json').read_text());results=[]
for k in [1,2,3,1686]:
 rd=bank/str(k);rd.mkdir(exist_ok=True);(rd/'user-data').mkdir(exist_ok=True);shutil.copy2('/home/icasula/e3-t99-bank/d11-original.spv',rd/'d11.spv')
 if k in [1,1686]:manifest=Path('/home/icasula/e3-t5-f952-20261123')/('generic-'+f'{k:03d}'+'-v1/manifest.json');target=0x55c20000 if k==1 else 0x56420000
 else:
  cap=Path('/home/icasula/e3-t8b-dirty-scanner-v10-20261124/bink-caps')/f'flip_{k:03d}.me1cap';f=cap.open('rb');h=struct.unpack('<6I',f.read(24));subs=[struct.unpack('<4Q',f.read(32)) for _ in range(h[3])];ranges=[]
  for _ in range(h[4]):
   a,n=struct.unpack('<2Q',f.read(16));ranges.append(dict(guest=a,size=n,file_offset=f.tell()));f.seek(n,1)
  colors=[]
  for ad,sz,_,_ in subs:
   rr=next(x for x in ranges if x['guest']<=ad and ad+sz<=x['guest']+x['size']);f.seek(rr['file_offset']+ad-rr['guest']);b=struct.unpack('<'+'I'*(sz//4),f.read(sz));i=0
   while i<len(b):
    hh=b[i]
    if hh>>30==2:i+=1;continue
    count=((hh>>16)&16383)+1;op=(hh>>8)&255;body=b[i+1:i+1+count]
    if op==0x69 and (body[0]&65535)<=0x318<(body[0]&65535)+len(body)-1:colors.append(body[1+0x318-(body[0]&65535)]<<8)
    i+=count+1
  target=colors[-1];d=dict(template,capture=str(cap),sha256=hashlib.file_digest(cap.open('rb'),'sha256').hexdigest(),bytes=cap.stat().st_size,submits=[dict(zip(['dcb','dcb_bytes','ccb','ccb_bytes'],x)) for x in subs],ranges=ranges);d['original_capture']=str(cap);d['presentation']=dict(address=target,flip=k,width=1920,height=1080,pitch=1920,pixel_format=2147483648,source='actual final SET_CONTEXT_REG CB_COLOR0_BASE; shared1920x1080 VideoOut configuration');manifest=rd/'manifest.json';manifest.write_text(json.dumps(d,indent=2))
 env=dict(os.environ,T87_PATCH=str(rd),VK_DRIVER_FILES='/usr/share/vulkan/icd.d/lvp_icd.json',SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1',XDG_DATA_HOME=str(rd/'user-data'));env.pop('T99_ON',None)
 with (rd/'replay.log').open('w') as f:subprocess.run(['/usr/bin/xvfb-run','-a','/home/icasula/e3-t99-bank/replay',str(manifest),hex(target)],cwd=rd,env=env,stdout=f,stderr=f,check=True,timeout=240)
 image=(rd/'present-0.rgba').read_bytes();r=dict(capture=k,source_Bink_frame=k+1 if k<1686 else None,target=hex(target),sha256=hashlib.sha256(image).hexdigest(),bytes=len(image))
 if k==1:assert r['sha256']=='e222d89381b99468ba5b3cf91dae5b9dd617bb0e57d3fcb64db44c01c990a881'
 if k==1686:
  old=Path('/home/icasula/e3-t77-bank-20261125a/stages-1686/present-0.rgba').read_bytes();changed=sum(image[i:i+4]!=old[i:i+4] for i in range(0,len(image),4));delta=max(abs(x-y) for x,y in zip(image,old));assert changed<=40 and delta<=1;r.update(changed_pixels_vs_T77=changed,max_delta=delta)
 results.append(r);print(r,flush=True);(bank/'frames.json').write_text(json.dumps(results,indent=2))
# Save complete official RAD uploads2,3,4, with the public frame counters logged at each.
source=Path('/home/icasula/e3-t92-full-frame/tests/t92_full_frame/rad_hook.c').read_text().replace('if(count<3)','if(count<5)').replace('if(count==3)_exit(0)','if(count==5)_exit(0)').replace('if(count==2){','if(count>=2&&count<=4){').replace('FILE*out=fopen(path,"wb");','char file[4096];snprintf(file,sizeof(file),"%s/rad-frame%d.bgra",path,count);FILE*out=fopen(file,"wb");')
(bank/'rad_hook.c').write_text(source);subprocess.run(['clang-19','-shared','-fPIC',str(bank/'rad_hook.c'),'-ldl','-o',str(bank/'rad_hook.so')],check=True)
with (bank/'xvfb.log').open('w') as xf:
 x=subprocess.Popen(['Xvfb',':203','-screen','0','3200x1800x24','-ac','-nolisten','tcp'],stdout=xf,stderr=xf)
 try:
  time.sleep(1);env=dict(os.environ,DISPLAY=':203',LD_PRELOAD=str(bank/'rad_hook.so'),LIBGL_ALWAYS_SOFTWARE='1',T92_RGB=str(bank))
  with (bank/'rad.log').open('w') as f:subprocess.run(['/home/icasula/e3-t86-bank/linux/BinkPlayer64','/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/ME1/BioGame/Movies/GLO_Relay_LOAD.bik','-a','-n'],env=env,stdout=f,stderr=f,check=True,timeout=20)
 finally:x.terminate();x.wait()
log=(bank/'rad.log').read_text();assert 'SAMPLE 2 99a9cb80fab255cb' in log
for k in [2,3,4]:assert f'2880 1620 399 {k+1} {k} 10000000 333333' in log and (bank/f'rad-frame{k}.bgra').stat().st_size==2880*1620*4
