from pathlib import Path
import subprocess,json,hashlib,shutil
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'out/t1049';O.mkdir(parents=True,exist_ok=True)
REL='renderer/switch_videocore/nro32/src/video_core/texture_cache/texture_cache.cpp'
H=Path('/home/icasula/e1-t992-import-rescan/out/t992/tree/video_core/texture_cache/image.h').read_text()
def block(s,needle):
 a=s.index(needle);start=s.index('{',a);depth=1;b=start+1
 while depth:
  depth+=(s[b]=='{')-(s[b]=='}');b+=1
 return s[a:b]
enum=block(H,'enum ImageFlagBits')+';';pred=block(H,'bool SafeToDownload()')
results={}
for variant in ['before','after']:
 source=subprocess.check_output(['git','-C',str(R),'show','75213b85:'+REL],text=True) if variant=='before' else (R/REL).read_text()
 function=block(source,'ImageId TextureCache::ExpandImage')
 fixture=(T/'fixture.cpp').read_text().replace('@ENUM@',enum).replace('@PREDICATE@',pred).replace('@FUNCTION@',function)
 p=O/(variant+'.cpp');p.write_text(fixture);exe=O/variant
 cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','-std=c++20','-O2','-ffreestanding','-fno-exceptions','-fno-rtti','-fno-stack-protector','-nostdlib','-static','-Wl,-e,_start',str(p),'-o',str(exe)]
 with (O/(variant+'-compile.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=f,check=True)
 run=subprocess.run(['qemu-aarch64-static',str(exe)],capture_output=True,text=True,timeout=30)
 (O/(variant+'-qemu.log')).write_text(run.stdout+run.stderr)
 assert run.returncode==(1 if variant=='before' else 0),(variant,run)
 assert run.stdout.splitlines()[-1]==('2880' if variant=='before' else '0')
 results[variant]=dict(command=cmd,elf_sha256=hashlib.sha256(exe.read_bytes()).hexdigest(),qemu_returncode=run.returncode,output=run.stdout,extracted_function_sha256=hashlib.sha256(function.encode()).hexdigest())
 print(variant,run.stdout.strip(),flush=True)
# Same freestanding ARM64 ELF on Thor; no libc or Android SDK changes.
W=Path('/mnt/v/masseffect/me1-sw2/out/t1049');W.mkdir(parents=True,exist_ok=True)
a=['/mnt/c/Users/halco/AppData/Local/Android/Sdk/platform-tools/adb.exe','-s','ff1a3e43']
for variant in ['before','after']:
 p=W/('t1049-'+variant);shutil.copy2(O/variant,p);remote='/data/local/tmp/me1-bank/'+p.name
 subprocess.run(a+['push','V:\\masseffect\\me1-sw2\\out\\t1049\\'+p.name,remote],check=True,capture_output=True,text=True,timeout=30)
 run=subprocess.run(a+['shell',f'chmod 700 {remote} && {remote}'],capture_output=True,text=True,timeout=30)
 (O/(variant+'-thor.log')).write_text(run.stdout+run.stderr)
 assert run.returncode==(1 if variant=='before' else 0),(variant,run)
 results[variant]['thor_returncode']=run.returncode
 print('Thor',variant,run.stdout.strip(),flush=True)
(O/'test-results.json').write_text(json.dumps(dict(cases_per_variant=3072,scope='Exact extracted production ExpandImage and SafeToDownload, simulated upload/copy/lifetime endpoints; no Vulkan or guest validation',results=results),indent=2)+'\n')
