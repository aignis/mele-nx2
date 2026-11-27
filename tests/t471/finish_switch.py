from pathlib import Path
import subprocess,json,concurrent.futures,shutil,hashlib
out=Path('/home/icasula/e3-t471-sprint60-diag');commands={}
for f in out.glob('*.cpp.o.json'):
 c=json.loads(f.read_text());commands[Path(c[c.index('-o')+1])]=c
pending=[]
for obj,c in commands.items():
 dep=obj.with_suffix('.d');src=Path(c[c.index('-c')+1]);files=[src]
 if dep.exists():files += [Path(x) for x in dep.read_text().replace('\\\n',' ').split()[1:] if Path(x).exists()]
 if not obj.exists() or not dep.exists() or (dep.exists() and '/build/src/video_core/host_shaders/' in dep.read_text()) or any(x.stat().st_mtime>obj.stat().st_mtime for x in files):pending.append((obj,c))
def build(row):
 obj,c=row
 with (out/(obj.name+'.log')).open('w') as log:r=subprocess.run(c,stdout=log,stderr=log)
 print(obj.name,r.returncode,flush=True);return r.returncode
results=list(concurrent.futures.ThreadPoolExecutor(3).map(build,pending));assert not any(results)
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';lib=out/'libshadps4_videocore_sw2.a';shutil.copy2('/home/icasula/e1-t408-nro40/libshadps4_videocore_sw2.a',lib)
subprocess.run([ar,'rU',str(lib),*[str(obj) for obj in commands]],check=True)
print('SHA256',hashlib.sha256(lib.read_bytes()).hexdigest())
