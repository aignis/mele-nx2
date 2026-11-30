from pathlib import Path
import subprocess,json,hashlib,os,shlex,shutil,sys
R=Path(os.environ["T1350_ROOT"]) if "T1350_ROOT" in os.environ else Path(__file__).resolve().parents[2];O=Path(sys.argv[1]) if len(sys.argv)>1 else R/'out/t1350-package';O.mkdir(parents=True,exist_ok=True)
P=Path('/mnt/v/masseffect/me1-sw2/out/t1334-candidate116');tool='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
D=R/'runtime/switch/build-1350-overlay-objects';D.mkdir(exist_ok=True)
(D/'flags.mk').write_text('.PHONY: print-flags\nprint-flags:\n\t@echo T1350_CC=$(CC)\n\t@echo T1350_CFLAGS=$(CFLAGS)\n')
env=os.environ|dict(DEVKITPRO='/opt/devkitpro',DEVKITA64='/opt/devkitpro/devkitA64',PATH='/opt/devkitpro/devkitA64/bin:'+os.environ['PATH'])
cmd=['make','-s','-f','../Makefile.runtime-lift','-f','flags.mk','print-flags','GFX=1','GFX_BACKEND=videocore','GFX_TARGET=1350-overlay-objects','ME1_AUDIO=1','HEAP=1','NORING=1','ME1_NATIVE_2CORE=1','T73_SIX_CORE=1','DEFINES=-MD -DLIFT_NOLOG -DME1_FAST_HLE=1','TOPDIR='+str(R/'runtime/switch'),'ROOT='+str(R),'PORTLIBS=/opt/devkitpro/portlibs/switch2']
flags=subprocess.check_output(cmd,cwd=D,env=env,text=True);(O/'make-flags.txt').write_text(flags)
args=shlex.split(next(x.split('=',1)[1] for x in flags.splitlines() if x.startswith('T1350_CFLAGS=')))
source=O/'source';source.mkdir(exist_ok=True)
shutil.copytree(P/'source',source/'video_core',dirs_exist_ok=True)
for name in ['t8_fps_hud.h','lift_hud_geometry.h']:shutil.copy2(R/'renderer/switch_videocore/t1302'/name,source/'video_core'/name)
old=json.loads((O/'native-receipt.json').read_text()) if '--runtime-only' in sys.argv else None
receipt={'task':'T1350','base116_archive_sha256':sha(P/'libshadps4_videocore_sw2.a'),'objects':[],'make_flags_command':cmd}
def build(name,src,command):
 dep=O/(name+'.d');obj=O/name
 c=command+['-MD','-MF',str(dep),'-c',str(src),'-o',str(obj)]
 with (O/(name+'.log')).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True,cwd=D,env=env)
 text=subprocess.check_output([tool+'readelf','-h','-S',str(obj)],text=True);assert 'AArch64' in text and '.gnu.lto' not in text
 dependencies=shlex.split(dep.read_text().split(':',1)[1].replace('\\\n',' '))
 deps={str(Path(x).resolve() if Path(x).is_absolute() else (D/x).resolve()):sha(Path(x) if Path(x).is_absolute() else D/x) for x in dependencies}
 normalized=O/(name+'.nodebug');subprocess.run([tool+'objcopy','--strip-debug',str(obj),str(normalized)],check=True)
 receipt['objects'].append(dict(name=name,source=str(src),source_sha256=sha(src),object_sha256=sha(obj),normalized_sha256=sha(normalized),compiler_sha256=sha(c[0]),command=c,cwd=str(D),dependencies=deps))
for name in ['lift_perf','lift_overlay']:build(name+'.o',R/'runtime/switch/source'/(name+'.c'),[tool+'gcc']+args)
native=json.loads((P/'native-receipt.json').read_text())['objects'];base=next(x for x in native if x['member']=='backend.cpp.o')['command'];base=base[:base.index('-MD')];base=[base[0],'-I'+str(source/'video_core')]+base[1:]
if old:receipt['objects'].append(next(x for x in old['objects'] if x['name']=='backend.cpp.o'))
else:build('backend.cpp.o',source/'video_core/backend.cpp',base)
archive=O/'libshadps4_videocore_sw2.a';shutil.copy2(P/archive.name,archive);subprocess.run([tool+'ar','r',str(archive),str(O/'backend.cpp.o')],check=True)
# Verify every member after replacing only backend.
def members(p):
 data=p.read_bytes();assert data[:8]==b'!<arch>\n';pos=8;names={};table=b''
 while pos<len(data):
  head=data[pos:pos+60];assert head[58:]==b'`\n';length=int(head[48:58]);name=head[:16].decode().strip();body=data[pos+60:pos+60+length];pos+=60+length+(length%2)
  if name=='//':table=body;continue
  if name=='/':continue
  if name.startswith('/') and name[1:].isdigit():name=table[int(name[1:]):].split(b'/\n')[0].decode()
  else:name=name.rstrip('/')
  assert name not in names;names[name]=hashlib.sha256(body).hexdigest()
 return names
a,b=members(P/archive.name),members(archive);assert a.keys()==b.keys();assert [n for n in a if a[n]!=b[n]]==['backend.cpp.o']
receipt['repo_sources']={str(p.relative_to(R)):sha(p) for p in [R/'runtime/switch/source/lift_perf.c',R/'runtime/switch/source/lift_overlay.c',R/'runtime/switch/source/lift_overlay.h',R/'runtime/switch/source/lift_instrumentation.h',R/'renderer/switch_videocore/t1302/lift_hud_geometry.h',R/'renderer/switch_videocore/t1302/t8_fps_hud.h']}
receipt.update(archive_sha256=sha(archive),changed_members=['backend.cpp.o'],unchanged_members=len(a)-1,base_backend_sha256=a['backend.cpp.o'])
(O/'native-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print('PASS 3 AArch64 objects, no LTO; backend-only replacement, '+str(len(a)-1)+' members identical')
