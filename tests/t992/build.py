from pathlib import Path
import subprocess,json,shutil,hashlib,tempfile
r=Path(__file__).resolve().parents[2];o=r/'out/t992';o.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e3-t964-graphics72-import/out/t964')
b=Path('/home/icasula/e2-t72-all-in-one/out/t72/library');t881=Path('/home/icasula/e3-t881-graphics72/out/t881')
tree=o/'tree';ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def free():
 n=int(subprocess.check_output(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command','(Get-PSDrive C).Free'],text=True).strip());assert n>=20*1024**3;return n
before=free();lib=base/'libshadps4_videocore_sw2.a'
assert sha(lib)=='e1cd06ea352e1a3db737113b9d58d9a149d66be18b1425ad254f55fabf35a145'
if not tree.exists():shutil.copytree(base/'tree',tree,symlinks=True)
files={'t992_import_rescan.h':'include/t992_import_rescan.h','t8_diag_switches.h':'include/t8_diag_switches.h','t8_diag_switches.cpp':'diagnostics/t8_diag_switches.cpp','video_core/buffer_cache/buffer_cache.cpp':'nro32/src/video_core/buffer_cache/buffer_cache.cpp'}
for dest,src in files.items():shutil.copy2(r/'renderer/switch_videocore'/src,tree/dest)
# Every TU including defaults is rebuilt. All other archive members remain exact83.
plans=[]
for recipe in sorted(b.glob('*.o.json')):
 name=recipe.name[:-5];old=next(x for x in [base,t881,b] if (x/(name+'.d')).exists())
 deps=(old/(name+'.d')).read_text().replace(chr(92)+chr(10),' ').split()[1:]
 if not any(Path(x).name in ['t8_diag_switches.h','buffer_cache.cpp'] for x in deps):continue
 cmd=json.loads((old/(name+'.json')).read_text())
 def mapped(arg):
  prefix='-I' if arg.startswith('-I') else ''
  val=arg[len(prefix):]
  for root in [base/'tree',t881/'tree',b/'tree']:
   if val==str(root) or val.startswith(str(root)+'/'):return prefix+str(tree)+val[len(str(root)):]
  return arg
 cmd=[mapped(x) for x in cmd]
 plans.append(dict(object=name,command=cmd))
print('PLAN',len(plans),[x['object'] for x in plans],flush=True)
(o/'plan.json').write_text(json.dumps(plans,indent=2))
receipts={}
for variant,enabled in [('control-full',0),('probe-full',1)]:
 out=o/variant;out.mkdir(exist_ok=True);rebuilt=[]
 for plan in plans:
  name=plan['object']
  # Only the imported buffer TU depends on the probe; reuse other control objects.
  if enabled and name!='src__video_core__buffer_cache__buffer_cache.cpp.o':
   shutil.copy2(o/'control-full'/name,out/name);continue
  cmd=plan['command'][:];cmd[1:1]=['-DT8_HASH_DEFAULT=T8_HASH_FULL',f'-DT992_IMPORT_RESCAN={enabled}']
  cmd[cmd.index('-o')+1]=str(out/name);cmd[cmd.index('-MF')+1]=str(out/(name+'.d'))
  free()
  (out/(name+'.json')).write_text(json.dumps(cmd,indent=2))
  with (out/(name+'.log')).open('w') as log:subprocess.run(cmd,stdout=log,stderr=log,check=True)
  rebuilt.append(name);print('PASS',variant,name,flush=True)
 archive=out/lib.name;shutil.copy2(lib,archive)
 subprocess.run([ar,'r',str(archive),*[str(out/x['object']) for x in plans]],check=True);subprocess.run([ar,'s',str(archive)],check=True)
 names=subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();assert subprocess.check_output([ar,'t',str(archive)],text=True).splitlines()==names
 with tempfile.TemporaryDirectory(dir=o) as tmp:
  z=Path(tmp);(z/'a').mkdir();(z/'b').mkdir()
  subprocess.run([ar,'x',str(lib)],cwd=z/'a',check=True);subprocess.run([ar,'x',str(archive)],cwd=z/'b',check=True)
  changed={x['object'] for x in plans}
  hashes={}
  for name in names:
   assert sha(z/'b'/name)==sha(out/name if name in changed else z/'a'/name),name
   hashes[name]=sha(z/'b'/name)
  assert b'T992 request=' in (z/'b'/'src__video_core__buffer_cache__buffer_cache.cpp.o').read_bytes() if enabled else b'T992 request=' not in (z/'b'/'src__video_core__buffer_cache__buffer_cache.cpp.o').read_bytes()
 receipts[variant]=dict(library=str(archive),sha256=sha(archive),hash_mode='HASH_FULL',probe_enabled=bool(enabled),members=hashes,rebuilt=rebuilt)
# Exact difference between matched control and probe is one buffer-cache object.
a=receipts['control-full']['members'];c=receipts['probe-full']['members'];delta=[n for n in a if a[n]!=c[n]];assert delta==['src__video_core__buffer_cache__buffer_cache.cpp.o'],delta
manifest={str(f.relative_to(tree)):sha(f) for f in tree.rglob('*') if f.is_file()}
(o/'source-tree.json').write_text(json.dumps(manifest,indent=2))
receipt=dict(base83_library=str(lib),base83_sha256=sha(lib),variants=receipts,variant_delta=delta,source_tree=str(tree),source_manifest_sha256=sha(o/'source-tree.json'),free_before=before,free_after=free(),physical_validation=False,limitations='Finish changes timing and does not stop guest; no DeviceLost conclusion')
(o/'delivery.json').write_text(json.dumps(receipt,indent=2)+'\n');print('DELIVERY',[(k,v['sha256']) for k,v in receipts.items()],flush=True)
