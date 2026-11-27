from pathlib import Path
import subprocess,json,shutil
r=Path(__file__).resolve().parents[2];out=r/'out/nro50-library';base=Path('/home/icasula/e3-t529-nro49-build');lib=out/'libshadps4_videocore_sw2.a'
jobs=[json.loads(f.read_text()) for f in sorted(out.glob('*.o.json'))]
assert len(jobs)==97
for c in jobs:
 obj=Path(c[c.index('-o')+1]);assert obj.exists() and obj.stat().st_mtime>=Path(c[c.index('-c')+1]).stat().st_mtime
 assert Path(c[c.index('-MF')+1]).exists()
shutil.copy2(base/lib.name,lib)
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rs',str(lib),*[c[c.index('-o')+1] for c in jobs]],check=True)
print('SEALED_LIBRARY_PASS 97 rebuilt project TU; baseline external members preserved')
