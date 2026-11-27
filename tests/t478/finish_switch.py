from pathlib import Path
import subprocess,json,concurrent.futures,shutil,hashlib
out=Path('/home/icasula/e3-t478-phase0');repo=Path(__file__).resolve().parents[2]
# Bring the materialized headers to final source revision.
for f in (repo/'renderer/switch_videocore/include').iterdir():
 if f.is_file() and (not (out/'tree'/f.name).exists() or f.read_bytes()!=(out/'tree'/f.name).read_bytes()):shutil.copy2(f,out/'tree'/f.name)
commands={}
for f in out.glob('*.o.json'):
 c=json.loads(f.read_text());obj=Path(c[c.index('-o')+1])
 if obj.name=='platform.cpp.o':
  obj=out/'platform.o';c[c.index('-o')+1]=str(obj);c[c.index('-MF')+1]=str(out/'platform.d')
 commands[obj]=c
pending=[]
for obj,c in commands.items():
 dep=Path(c[c.index('-MF')+1]);src=Path(c[c.index('-c')+1]);files=[src]
 if dep.exists():files += [Path(x) for x in dep.read_text().replace('\\\n',' ').split()[1:] if Path(x).exists()]
 if not obj.exists() or not dep.exists() or any(x.stat().st_mtime>obj.stat().st_mtime for x in files):pending.append((obj,c))
def build(row):
 obj,c=row
 with (out/(obj.name+'.log')).open('w') as log:r=subprocess.run(c,stdout=log,stderr=log)
 print(obj.name,r.returncode,flush=True);return r.returncode
assert not any(concurrent.futures.ThreadPoolExecutor(3).map(build,pending))
lib=out/'libshadps4_videocore_sw2.a';shutil.copy2('/home/icasula/e1-t408-nro40/libshadps4_videocore_sw2.a',lib)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rU',str(lib),*[str(obj) for obj in commands]],check=True)
print('SHA256',hashlib.sha256(lib.read_bytes()).hexdigest())
