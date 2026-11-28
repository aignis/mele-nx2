from pathlib import Path
import subprocess,json,shutil,concurrent.futures,hashlib,sys
r=Path(__file__).resolve().parents[1];o=r/'out/t72/library';o.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e2-integration-me1/out/nro54-library');old=Path('/home/icasula/e3-t529-nro49-build');tree=o/'tree'
if not tree.exists():shutil.copytree(base/'tree',tree,symlinks=True,dirs_exist_ok=True)
for src in ['include','diagnostics','nro32/src']:shutil.copytree(r/'renderer/switch_videocore'/src,tree,dirs_exist_ok=True)
shutil.copyfile(r/'renderer/switch_videocore/abi/backend.cpp',tree/'backend.cpp')
for p in (r/'runtime/switch/source').glob('*.h'):shutil.copy2(p,tree/p.name)
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
names=subprocess.check_output([ar,'t',str(base/'libshadps4_videocore_sw2.a')],text=True).splitlines()
template=json.loads(next(old.glob('*.json')).read_text());jobs=[]
for n in names:
 f=base/(n+'.json')
 if not f.exists():f=old/(n+'.json')
 if f.exists():
  cmd=json.loads(f.read_text());cmd=[x.replace(str(f.parent/'tree'),str(tree)).replace(str(f.parent),str(o)).replace('/home/icasula/e2-integration-me1/runtime',str(r/'runtime')) for x in cmd]
 else:
  src=tree/n.removesuffix('.o').removeprefix('src__').replace('__','/')
  if not src.exists():continue
  cmd=[x.replace(str(old/'tree'),str(tree)).replace(str(old),str(o)) for x in template]
  cmd[cmd.index('-c')+1]=str(src)
 if n=='t8_diag_switches.cpp.o':cmd[cmd.index('-c')+1]=str(r/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp')
 if '-DT577_ENABLE=1' not in cmd:cmd.insert(1,'-DT577_ENABLE=1')
 if '-MD' not in cmd:cmd.insert(1,'-MD')
 cmd[cmd.index('-MF')+1]=str(o/(n+'.d'));cmd[cmd.index('-o')+1]=str(o/n)
 (o/(n+'.json')).write_text(json.dumps(cmd,indent=2));jobs.append((n,cmd))
def compile(job):
 n,cmd=job
 if '--resume' in sys.argv and (o/n).exists():return
 with (o/(n+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
 print('PASS',n,flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(compile,jobs))
lib=o/'libshadps4_videocore_sw2.a';shutil.copy2(base/lib.name,lib)
subprocess.run([ar,'r',str(lib)]+[str(o/n) for n,_ in jobs],check=True);subprocess.run([ar,'s',str(lib)],check=True)
(o/'receipt.json').write_text(json.dumps({'rebuilt':[n for n,_ in jobs],'unchanged_external':[n for n in names if n not in [j[0] for j in jobs]],'sha256':hashlib.sha256(lib.read_bytes()).hexdigest()},indent=2))
