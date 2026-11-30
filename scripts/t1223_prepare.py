"""T1223 (LTO runtime y HLE): freeze effective84 inputs and reconstruct baseline."""
from pathlib import Path
import hashlib,json,os,shutil,subprocess,sys
R=Path(__file__).resolve().parents[1];O=R/'out/t1223';BD=Path('/home/icasula/e2-t1008-nro84/runtime/switch/build-84-object-wakes-ME1')
I=Path('/mnt/v/masseffect/me1-sw2/out/profiler84-runtime-inputs');F=O/'snapshot';T='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,x):p.write_text(json.dumps(x,indent=2)+'\n')
def main():
 assert not (O/'inputs.json').exists()
 for d in ['snapshot','originals','normal','lto','logs','comparisons']: (O/d).mkdir(exist_ok=True)
 expected=json.loads(Path('/home/icasula/e2-t1008-nro84/out/t1008/objects.json').read_text())['candidate']
 base=json.loads((I/'compile_commands.json').read_text())[0]['arguments'];base=base[:base.index('-MF')]
 base=[s.replace(str(I/'snapshot'),str(F)) for s in base]
 base += ['-I'+str(F/str(BD).lstrip('/')),'-I'+str(F/'home/icasula/e2-t72-all-in-one/runtime/switch/source')]
 rows=[];files={}
 def freeze(p):
  p=Path(p);dst=F/str(p).lstrip('/')
  if str(p) not in files:
   certified=I/'snapshot'/str(p).lstrip('/');src=certified if certified.exists() else p
   dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(src,dst)
   files[str(p)]=dict(source=str(src),sha256=sha(dst),frozen=str(dst))
  return dst
 for obj in sorted(BD.glob('*.o')):
  assert sha(obj)==expected[obj.name],obj
  deps=obj.with_suffix('.d').read_text().replace('\\\n',' ').split('\n')[0].split(':',1)[1].split()
  src=Path(deps[0]);src=src if src.is_absolute() else BD/src
  if src.suffix not in ('.c','.cpp'):continue
  for dep in deps:
   p=Path(dep);p=p if p.is_absolute() else BD/p
   freeze(p)
  source=freeze(src)
  if obj.name=='sw_libc_shims.o':
   exact=Path('/home/icasula/e1-t1008-object-wakes83/out/t1008/sw_libc_shims.c');shutil.copy2(exact,source);files[str(src)]=dict(source=str(exact),sha256=sha(source),frozen=str(source))
  shutil.copy2(obj,O/'originals'/obj.name)
  args=base.copy()
  extras=[]
  if src.suffix=='.cpp':
   args[0]=T+'g++'
   extras=['-std=gnu++20','-fno-exceptions'] if obj.name=='lift_audio3d.o' else ['-std=gnu++14','-fno-exceptions','-fno-rtti','-fno-threadsafe-statics','-fno-strict-aliasing','-DOOZ_HOST']
  if obj.name in ['lift_pm4_queue.o','sw_gnm_driver.o']:extras+=['-fno-strict-aliasing']
  if obj.name=='sw_gnm_driver.o':extras+=['-I'+str(F/'home/icasula/e2-t72-all-in-one/runtime/bare/gnm')]
  args+=extras
  rows.append(dict(name=obj.name,source=str(source),source_sha256=sha(source),original_sha256=sha(obj),base_arguments=args))
 write(O/'inputs.json',dict(reference_commit='f3d2e32abe4d41d9b773c97bcdeef722beaf7c57',integration_base=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip(),reference_nro_sha256='4846aa86bc4e962e72233fceffbf2301b5cffd54632d166bd6f6e04bdfd991f8',objects=rows,files=files,unchanged_assembly=[p.name for p in BD.glob('*.o') if p.name not in [x['name'] for x in rows]]))
 print('FROZEN',len(rows),'translation units',len(files),'files',flush=True)
if __name__=='__main__':main()
