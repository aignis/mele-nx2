from pathlib import Path
import subprocess,json,shutil,hashlib,sys,tempfile
r=Path(__file__).resolve().parents[2];o=r/'out/t1024';o.mkdir(parents=True,exist_ok=True)
b=Path('/home/icasula/e2-t72-all-in-one/out/t72/library')
t881=Path('/home/icasula/e3-t881-graphics72/out/t881');t961=Path('/home/icasula/e3-t961-import-progress/out/t961')
previous_manifest=json.loads((o/'source-tree.json').read_text()) if (o/'source-tree.json').exists() else {}
tree=o/'tree';ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';nm=ar.replace('-ar','-nm')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def free():
 value=int(subprocess.check_output(['/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe','-NoProfile','-Command','(Get-PSDrive C).Free'],text=True).strip())
 assert value>=20*1024**3,f'C: below 20 GiB: {value}; paused'
 return value
before=free();receipts={}
saved_manifest=json.loads((o/'delivery.json').read_text())['source_manifest_sha256'] if '--audit-existing' in sys.argv else None
for tag,root in [('T881',t881),('T961',t961)]:
 d=json.loads((root/'delivery.json').read_text());assert sha(Path(d['library']))==d['sha256'];receipts[tag]=d
assert sha(b/'libshadps4_videocore_sw2.a')=='cc1564eff9253a4fb6a14f1cf5824e4b59588e0b1b00b78145dfae8575c4f9ca'
# Contrast both effective deliveries, not just Git overlays: generated shared
# headers and structure layouts must agree before retaining any 72 objects.
shared_delta=[];added=[]
for f in (t961/'tree').rglob('*'):
 if not f.is_file():continue
 rel=f.relative_to(t961/'tree');old=t881/'tree'/rel
 if not old.is_file():added.append(str(rel));continue
 if sha(f)!=sha(old):shared_delta.append(str(rel))
assert not [f for f in shared_delta if f.endswith(('.h','.hpp'))],shared_delta
expected={'backend.cpp','t196_buffer_diag.cpp','t8_oom_diag.cpp','t8_diag_switches.cpp','video_core/cache_storage.cpp','video_core/texture_cache/image.cpp','video_core/renderer_vulkan/vk_pipeline_cache.cpp','video_core/renderer_vulkan/vk_pipeline_serialization.cpp','video_core/renderer_vulkan/vk_scheduler.cpp'}
assert set(shared_delta)==expected,shared_delta
(o/'input-source-delta.json').write_text(json.dumps(dict(changed=sorted(shared_delta),added=sorted(added),shared_headers_identical=True),indent=2)+'\n')
if not tree.exists():shutil.copytree(t881/'tree',tree,symlinks=True,ignore=shutil.ignore_patterns('src'))
if not (tree/'src').exists():(tree/'src').symlink_to('.')
origins={}
for sub in ['include','diagnostics','nro32/src']:
 src=r/'renderer/switch_videocore'/sub
 for f in src.rglob('*'):
  if f.is_file():
   target=tree/f.relative_to(src);target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,target);origins[str(target.relative_to(tree))]=str(f.relative_to(r))
for f in (r/'runtime/switch/source').glob('*.h'):
 shutil.copy2(f,tree/f.name);origins[f.name]=str(f.relative_to(r))
shutil.copy2(r/'renderer/switch_videocore/abi/backend.cpp',tree/'backend.cpp');origins['backend.cpp']='renderer/switch_videocore/abi/backend.cpp'
shutil.copy2(r/'renderer/switch_videocore/platform.cpp',tree/'platform.cpp');origins['platform.cpp']='renderer/switch_videocore/platform.cpp'
# Flat effective tree: diagnostics originally used repository-relative runtime paths.
# Resolve those includes inside the one tree rather than borrowing another branch.
for f in tree.glob('*.cpp'):
 s=f.read_text().replace('../../../runtime/switch/source/','')
 for prefix in ['/home/icasula/e3-t881-graphics72/runtime/switch/source/','/home/icasula/e2-t72-all-in-one/runtime/switch/source/']:
  s=s.replace(prefix,'')
 f.write_text(s)

def mapped(q):
 for root in [b,t881,t961]:
  if q.is_relative_to(root/'tree'):return tree/q.relative_to(root/'tree')
 for repo in [b.parents[2],t881.parents[1],t961.parents[1]]:
  for sub in ['runtime/switch/source','renderer/switch_videocore/diagnostics','renderer/switch_videocore/include','renderer/switch_videocore/nro32/src']:
   if q.is_relative_to(repo/sub):return tree/q.relative_to(repo/sub)
 return q

# Use the actual effective T881 members' recipes/dependencies, not stale 72
# recipes for its three replaced objects. Changed dependencies force a rebuild.
plans=[];inherited=[];all_deps={}
for recipe in sorted(b.glob('*.o.json')):
 name=recipe.name[:-5];old=t881 if (t881/(name+'.d')).exists() else b
 cmd=json.loads((old/(name+'.json')).read_text());deps=(old/(name+'.d')).read_text().replace(chr(92)+chr(10),' ').split()[1:]
 reasons=[]
 for token in deps:
  q=Path(token)
  if not q.is_file():raise RuntimeError('missing preserved dependency '+str(q))
  dest=mapped(q)
  if dest!=q:
   assert dest.is_file(),str(dest)
   if sha(q)!=sha(dest):reasons.append(str(dest.relative_to(tree)))
   all_deps[str(dest.relative_to(tree))]=sha(dest)
 source=Path(cmd[cmd.index('-c')+1]);new_source=mapped(source)
 if sha(source)!=sha(new_source):reasons.append(str(new_source.relative_to(tree)))
 if not reasons:inherited.append(name);continue
 revised=[]
 for arg in cmd:
  if arg.startswith('-I'):arg='-I'+str(mapped(Path(arg[2:])))
  elif arg.startswith('/'):arg=str(mapped(Path(arg)))
  revised.append(arg)
 revised[revised.index('-o')+1]=str(o/name);revised[revised.index('-MF')+1]=str(o/(name+'.d'))
 plans.append(dict(object=name,source=str(new_source.relative_to(tree)),reasons=sorted(set(reasons)),command=revised))
manifest={str(f.relative_to(tree)):dict(sha256=sha(f),origin=origins.get(str(f.relative_to(tree)),'T881 effective tree inherited from exact 72')) for f in tree.rglob('*') if f.is_file()}
(o/'source-tree.json').write_text(json.dumps(manifest,indent=2)+'\n')
if saved_manifest:assert sha(o/'source-tree.json')==saved_manifest,'sources changed since compilation'
(o/'plan.json').write_text(json.dumps(dict(objects=plans,inherited_recipes=inherited,dependencies=all_deps),indent=2)+'\n')
print('PLAN',len(plans),'rebuilds:',','.join(p['object'] for p in plans),flush=True)
if '--plan' in sys.argv:sys.exit(0)
def compile_plan(plan):
 free();name=plan['object']
 if '--audit-existing' in sys.argv:assert json.loads((o/(name+'.json')).read_text())==plan['command']
 stamp_path=o/(name+'.deps.json')
 previous=json.loads(stamp_path.read_text()) if stamp_path.exists() else {}
 (o/(name+'.json')).write_text(json.dumps(plan['command'],indent=2))
 def dependencies():
  return {str(Path(token)):sha(Path(token)) for token in (o/(name+'.d')).read_text().replace(chr(92)+chr(10),' ').split()[1:] if Path(token).is_file()}
 if '--audit-existing' not in sys.argv:
  unchanged=(o/name).is_file() and previous.get('command')==plan['command'] and previous.get('object_sha256')==sha(o/name) and previous.get('dependencies')==dependencies()
  if not unchanged:
   with (o/(name+'.log')).open('w') as log:subprocess.run(plan['command'],stdout=log,stderr=log,check=True)
  else:print('UNCHANGED OBJECT',name,flush=True)
  stamp_path.write_text(json.dumps(dict(command=plan['command'],object_sha256=sha(o/name),dependencies=dependencies()),indent=2))
 else:
  assert previous.get('object_sha256')==sha(o/name) and previous.get('dependencies')==dependencies(),name
 assert (o/name).is_file()
 # Every project dependency of the rebuilt TU must resolve to the effective tree.
 for token in (o/(name+'.d')).read_text().replace(chr(92)+chr(10),' ').split()[1:]:
  q=Path(token)
  for root in [b,t881,t961]:assert not q.is_relative_to(root),str(q)
 plan['sha256']=sha(o/name)
 print('SWITCH PASS',name,flush=True)
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(max_workers=2) as pool:
 list(pool.map(compile_plan,plans))
lib=o/'libshadps4_videocore_sw2.a';shutil.copy2(t881/lib.name,lib)
subprocess.run([ar,'r',str(lib),*[str(o/p['object']) for p in plans]],check=True);subprocess.run([ar,'s',str(lib)],check=True)
names=subprocess.check_output([ar,'t',str(lib)],text=True).splitlines()
assert names==subprocess.check_output([ar,'t',str(t881/lib.name)],text=True).splitlines()
changed={p['object'] for p in plans}
with tempfile.TemporaryDirectory(dir=o) as tmp:
 z=Path(tmp);(z/'old').mkdir();(z/'new').mkdir()
 subprocess.run([ar,'x',str(t881/lib.name)],cwd=z/'old',check=True);subprocess.run([ar,'x',str(lib)],cwd=z/'new',check=True)
 for name in names:
  assert sha(z/'new'/name)==sha(o/name if name in changed else z/'old'/name),name
 # Actual T718 recovery and bounded image diagnostic survive composition.
 assert b'T718' in (z/'new'/'src__video_core__texture_cache__texture_cache.cpp.o').read_bytes()
 assert b'T881_IMAGE' in (z/'new'/'src__video_core__texture_cache__image.cpp.o').read_bytes()
def abi(path):
 return sorted(l.split()[-1] for l in subprocess.check_output([nm,'-g','--defined-only',str(path)],text=True).splitlines() if l.split() and l.split()[-1].startswith('lift_vc_'))
assert abi(lib)==abi(t881/lib.name)
receipt=dict(base72='885e9288',inputs={tag:dict(library=d['library'],sha256=d['sha256']) for tag,d in receipts.items()},library=str(lib),sha256=sha(lib),objects=plans,members=len(names),inherited_members=len(names)-len(changed),source_tree=str(tree),source_manifest_sha256=sha(o/'source-tree.json'),plan_sha256=sha(o/'plan.json'),input_source_delta_sha256=sha(o/'input-source-delta.json'),free_before=before,free_after=free(),facade_unchanged=True,physical_validation=False)
(o/'delivery.json').write_text(json.dumps(receipt,indent=2)+'\n');print('DELIVERY',receipt['sha256'],flush=True)
