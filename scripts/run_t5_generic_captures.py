from pathlib import Path
import subprocess,json,os,resource,hashlib,struct,shutil,re
root=Path.home()/'e3-t5-f952-20261123'
base=json.loads((root/'capture/manifest-ext4.json').read_text())
binary=root/'t5_fullcap_metadata_v12'
for label,relative in [('1686','run-20261121-menu2/flip_1686.me1cap'),('001','run-20261122-movie/flip_001.me1cap')]:
 out=root/('generic-'+label+'-v1');out.mkdir(exist_ok=False)
 source=Path('/mnt/v/masseffect/me1-sw2/out/jobdump')/relative
 dest=root/'capture'/('generic-flip_'+label+'.me1cap')
 digest=hashlib.sha256()
 with source.open('rb') as inp,dest.open('xb') as output:
  while chunk:=inp.read(8<<20):digest.update(chunk);output.write(chunk)
 with dest.open('rb') as f:
  h=struct.unpack('<6I',f.read(24));subs=[struct.unpack('<4Q',f.read(32)) for _ in range(h[3])];ranges=[]
  for _ in range(h[4]):
   a,n=struct.unpack('<2Q',f.read(16));ranges.append(dict(guest=a,size=n,file_offset=f.tell()));f.seek(n,1)
  state={};draws=[];opcounts={}
  for a,n,_,_ in subs:
   r=next(r for r in ranges if r['guest']<=a and a+n<=r['guest']+r['size']);f.seek(r['file_offset']+a-r['guest']);w=struct.unpack('<'+'I'*(n//4),f.read(n));i=0
   while i<len(w):
    hd=w[i]
    if hd>>30==2:i+=1;continue
    assert hd>>30==3
    count=((hd>>16)&0x3fff)+1;op=(hd>>8)&255;data=w[i+1:i+1+count];opcounts[hex(op)]=opcounts.get(hex(op),0)+1
    assert op not in [0x3f,0x33], 'indirect buffer requires target audit expansion'
    if op==0x69:
     for j,v in enumerate(data[1:]):state[0xa000+(data[0]&0xffff)+j]=v
    if op in [0x24,0x25,0x27,0x2c,0x2d,0x30,0x35,0x38,0x9d]:draws.append(dict(dword=i,base=state.get(0xa318,0)<<8))
    i+=count+1
 assert draws and draws[-1]['base']
 address=draws[-1]['base']
 manifest=json.loads(json.dumps(base));manifest.update(capture=str(dest),original_capture=str(source),sha256=digest.hexdigest(),bytes=dest.stat().st_size,ranges=ranges,submits=[dict(zip(['dcb','dcb_bytes','ccb','ccb_bytes'],s)) for s in subs])
 manifest['presentation'].pop('source_sha256',None);manifest['presentation'].pop('attribute_guest',None)
 manifest['presentation'].update(address=address,flip=int(label),source='final CB_COLOR0_BASE of draw in captured DCB; format/size from corresponding VideoOut logs',buffer_index=None)
 (out/'manifest.json').write_text(json.dumps(manifest,indent=2));(out/'target-audit.json').write_text(json.dumps(dict(draws=draws,opcounts=opcounts,selected_address=hex(address)),indent=2))
 data=root/('generic-user-data-'+label);(data/'shadPS4').mkdir(parents=True)
 env=os.environ.copy();env.update(XDG_DATA_HOME=str(data),SDL_AUDIO_DRIVER='dummy',SDL_VIDEODRIVER='x11',LP_NUM_THREADS='1')
 cmd=['xvfb-run','-a','-e',str(out/'xvfb.log'),'-s','-screen 0 1280x720x24 -extension GLX',str(binary),str(out/'manifest.json'),'/mnt/v/masseffect/UP0006-CUSA19500_00-METR000000000000-A0100-V0100/eboot.bin',hex(address)]
 with (out/'stdout.log').open('w') as stdout,(out/'stderr.log').open('w') as stderr:
  r=subprocess.run(cmd,cwd=out,env=env,stdout=stdout,stderr=stderr,timeout=180,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)))
 result=dict(command=cmd,exit=r.returncode,binary_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),environment={k:env[k] for k in ['XDG_DATA_HOME','SDL_AUDIO_DRIVER','SDL_VIDEODRIVER','LP_NUM_THREADS']})
 (out/'result.json').write_text(json.dumps(result,indent=2));print(label,r.returncode,flush=True)
 if r.returncode:raise SystemExit(r.returncode)
 match=re.search(r'FULL_CAPTURE_SUBMITTED target=([0-9a-f]+) png=(\S+)',(out/'stdout.log').read_text());assert match and int(match[1],16)==address
 shutil.copy2(match[2],out/('flip_'+label+'_presented.png'))
