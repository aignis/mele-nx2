from pathlib import Path
import subprocess,shutil,json,hashlib,resource,sys,tempfile
H=Path(__file__).resolve().parent;P=Path('/mnt/v/masseffect/me1-sw2');O=P/'out/savedata-name-contract-fixed';S=P/'out/126-savedata-stat/source'
assert (H/'lift_savedata.c').read_text()==(S/'lift_savedata.c').read_text().replace("*p=='_'||","*p=='@'||*p=='_'||")
image=Path('/home/icasula/e2-t29-qemu-20261124/guest_image.bin');assert hashlib.sha256(image.read_bytes()).hexdigest()=='f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
SAN=['-fsanitize=address,undefined','-fno-sanitize-recover=all'] if '--sanitize' in sys.argv else []
if SAN: O=O/'sanitized'
O.mkdir(parents=True,exist_ok=True)
for n in ['prefix.c','roundtrip.inc','setup.c','run.py']:shutil.copy2(H/n,O/n) if H/n!=O/n else None
shutil.copy2(P/'out/126-real-profile-load/full-reader/imports.inc',O/'imports.inc')
source=(H/'prefix.c').read_text()+(H/'roundtrip.inc').read_text()+(H/'setup.c').read_text()+'''\n negatives();construct();for(int i=0;i<sizeof payload;i++)payload[i]=(i*73+19)&255;
 if(!strcmp(argv[3],"write")){for(int k=0;k<4;k++)write_save(names[k],k);}else verify();return 0;}\n'''
(O/'native.c').write_text(source)
cmds=[]
def run(c):
 cmds.append(c);r=subprocess.run(c,capture_output=True,text=True);assert r.returncode==0,r.stderr
for name in ['lift_savedata.c','lift_savedata_psf.cpp','psf_upstream/psf.cpp']:
 cpp=name.endswith('.cpp');run(['g++' if cpp else 'gcc','-std=c++23' if cpp else '-std=gnu11','-O1','-g','-pthread',*SAN,'-I'+str(S),'-I'+str(S/'psf_upstream'),'-c',str(H/name if name=='lift_savedata.c' else S/name),'-o',str(O/(Path(name).stem+'.o'))])
run(['gcc','-std=gnu11','-O1','-g','-fPIE',*SAN,'-I'+str(S),'-I'+str(O),'-c',str(O/'native.c'),'-o',str(O/'native.o')])
run(['g++','-pie','-pthread',*SAN,*[str(O/(n+'.o')) for n in ['native','lift_savedata','lift_savedata_psf','psf']],'-ldl','-o',str(O/'roundtrip')])
root=Path(tempfile.mkdtemp(prefix='synthetic-sd-',dir='/tmp'));(O/'sd-root.txt').write_text(str(root));shutil.copytree(P/'out/126-real-profile-load/input-copy',root,dirs_exist_ok=True)
(root/'268435457/link@escape').symlink_to('/tmp',target_is_directory=True)
results=[]
for mode in ['write','verify']:
 c=[str(O/'roundtrip'),'/home/icasula/e2-t29-qemu-20261124/guest_image.bin',str(root),mode];r=subprocess.run(c,capture_output=True,text=True,timeout=55,preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CORE,(0,0)));(O/(mode+'.log')).write_text(r.stdout+r.stderr);results.append(dict(mode=mode,rc=r.returncode));print(mode,r.returncode,r.stdout[-1800:],r.stderr[-1000:]);
 if r.returncode:break
# Parse persisted PSF independently; every metadata/icon/payload file is checked.
import struct
inventory=[]
icon=(P/'out/126-real-profile-load/input-copy/268435457/M1.GamerProfile/sce_sys/icon0.png').read_bytes()
for kind,name in enumerate(['Save_0042','QuickSave','AutoSave','ChapterSave']):
 slot=root/'268435457'/('M1.'+name.replace('_','@'));b=(slot/'sce_sys/param.sfo').read_bytes();magic,version,kt,dt,count=struct.unpack_from('<5I',b);assert magic==0x46535000
 fields={}
 for i in range(count):
  keyoff,fmt,n,cap,off=struct.unpack_from('<HHIII',b,20+i*16);key=b[kt+keyoff:].split(b'\0',1)[0].decode();value=b[dt+off:dt+off+n];fields[key]=value
 assert fields['SUBTITLE'].rstrip(b'\0')==('SubtitleProbe_'+name).encode()
 assert fields['DETAIL'].rstrip(b'\0')==('SyntheticCareer_'+name).encode()
 assert fields['SAVEDATA_DIRECTORY'].rstrip(b'\0')==('M1.'+name.replace('_','@')).encode()
 assert (slot/'sce_sys/icon0.png').read_bytes()==icon
 expected=bytes([kind])+bytes((i*73+19)&255 for i in range(1,257));assert (slot/(name+'.ps4sav')).read_bytes()==expected
 assert not (slot/'sce_sys/corrupted').exists()
 inventory.append(dict(name=name,payload_bytes=257,psf_fields={k:v.rstrip(b'\0').decode() for k,v in fields.items() if k in ['SUBTITLE','DETAIL','SAVEDATA_DIRECTORY']},files={str(f.relative_to(slot)):dict(bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest()) for f in slot.rglob('*') if f.is_file()}))
(O/'persisted-inventory.json').write_text(json.dumps(inventory,indent=2))
(O/'commands.json').write_text(json.dumps(cmds,indent=2));(O/'results.json').write_text(json.dumps(results,indent=2));assert len(results)==2 and all(r['rc']==0 for r in results)
