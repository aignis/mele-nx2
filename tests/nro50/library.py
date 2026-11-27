from pathlib import Path
import subprocess,json,shutil,concurrent.futures
r=Path(__file__).resolve().parents[2];base=Path('/home/icasula/e3-t529-nro49-build');out=r/'out/nro50-library';out.mkdir(parents=True,exist_ok=True);tree=out/'tree'
shutil.copytree(base/'tree',tree,dirs_exist_ok=True,symlinks=True)
for rel in ['nro32/src','nro32/include','include','diagnostics']:
 shutil.copytree(r/'renderer/switch_videocore'/rel,tree,dirs_exist_ok=True)
for rel in ['abi/backend.cpp','platform.cpp']:
 shutil.copy2(r/'renderer/switch_videocore'/rel,tree/Path(rel).name)
for f in tree.glob('*.cpp'):
 f.write_text(f.read_text().replace('../../../runtime/switch/source/',str(r/'runtime/switch/source')+'/'))
jobs=[]
for f in sorted(base.glob('*.o.json')):
 c=[x.replace(str(base/'tree'),str(tree)) for x in json.loads(f.read_text())]
 c[1:1]=['-I'+str(r/'runtime/switch/source')]
 c[c.index('-o')+1]=str(out/f.name[:-5]);c[c.index('-MF')+1]=str(out/(f.name[:-7]+'.d'))
 (out/f.name).write_text(json.dumps(c));jobs.append(c)
def run(c):
 dest=Path(c[c.index('-o')+1]);log=dest.with_suffix('.log')
 with log.open('w') as f:rc=subprocess.run(c,cwd=r,stdout=f,stderr=f).returncode
 print(dest.name,rc,flush=True);return rc
assert not any(concurrent.futures.ThreadPoolExecutor(3).map(run,jobs))
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';lib=out/'libshadps4_videocore_sw2.a'
shutil.copy2(base/lib.name,lib)
subprocess.run([ar,'rcs',str(lib),*[c[c.index('-o')+1] for c in jobs]],check=True)
print('FULL_LIBRARY_PASS',len(jobs),flush=True)
