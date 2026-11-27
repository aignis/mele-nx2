from pathlib import Path
import json,subprocess,concurrent.futures,shutil
r=Path('/home/icasula/e1-t537-crash-bink-instrument');e=Path('/home/icasula/e1-t537-evidence');base=Path('/home/icasula/e3-t529-nro49-build');out=e/'switch';out.mkdir(exist_ok=True)
tree=out/'tree'
shutil.copytree(base/'tree',tree,dirs_exist_ok=True,symlinks=True,ignore=shutil.ignore_patterns('src'))
for source_dir in [r/'renderer/switch_videocore/nro32/src',r/'renderer/switch_videocore/nro32/include',r/'renderer/switch_videocore/include',r/'renderer/switch_videocore/diagnostics']:
 shutil.copytree(source_dir,tree,dirs_exist_ok=True)
for name in ['t8_oom_diag.cpp','t196_buffer_diag.cpp','t8_diag_switches.cpp']:
 f=tree/name;f.write_text(f.read_text().replace('../../../runtime/switch/source/',str(r/'runtime/switch/source')+'/'))
changed=['vk_master_semaphore.cpp','vk_instance.cpp','vk_scheduler.cpp','vk_rasterizer.cpp','buffer.cpp','t8_diag_switches.cpp']
# diag options header has inline storage; recompile all its consumers using depfiles.
selected=[]
for f in base.glob('*.o.json'):
 c=json.loads(f.read_text());dep=base/(f.name[:-7]+'.d')
 text=dep.read_text() if dep.exists() else ''
 if any(c[c.index('-c')+1].endswith('/'+x) for x in changed) or 't8_diag_switches.h' in text: selected.append(f)
def compile(f):
 c=[x.replace(str(base/'tree'),str(tree)) for x in json.loads(f.read_text())]
 src=Path(c[c.index('-c')+1]);name=src.name
 if name=='t8_diag_switches.cpp':c[c.index('-c')+1]=str(tree/name)
 c[c.index('-o')+1]=str(out/f.name[:-5]);c[c.index('-MF')+1]=str(out/(f.name[:-7]+'.d'))
 (out/f.name).write_text(json.dumps(c));p=subprocess.run(c,capture_output=True,text=True);(out/(f.name+'.log')).write_text(p.stdout+p.stderr);return f.name,p.returncode
with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
 for name,rc in pool.map(compile,selected):
  print(name,rc,flush=True)
  if rc:raise SystemExit(1)
lib=out/'libshadps4_videocore_sw2.a';shutil.copy2(base/lib.name,lib)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(lib),*[str(out/f.name[:-5]) for f in selected]],check=True)
print('ARCHIVE',lib,flush=True)
