#!/usr/bin/env python3
from pathlib import Path
import subprocess,json,hashlib,shutil,concurrent.futures
r=Path(__file__).resolve().parents[2];o=r/'out/t881';o.mkdir(parents=True,exist_ok=True)
base=Path('/home/icasula/e2-t72-all-in-one/out/t72/library');tree=o/'tree'
ar='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar';nm=ar.replace('-ar','-nm');h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert h(base/'libshadps4_videocore_sw2.a')=='cc1564eff9253a4fb6a14f1cf5824e4b59588e0b1b00b78145dfae8575c4f9ca'
# Preserve and verify T718 original delivery; do not execute its existing banks.
prior=json.loads(Path('/home/icasula/e1-t718-safe-recovery/out/t718/delivery.json').read_text())
for obj in prior['objects']:assert h(Path(obj['object']))==obj['sha256']
# Before overlaying, compare all inherited repository dependencies to exact 72.
checked={}
for dep in base.glob('*.d'):
 for token in dep.read_text().replace(chr(92)+chr(10),' ').split()[1:]:
  q=Path(token)
  if not q.is_file():continue
  if q.is_relative_to(base/'tree'):
   rel=q.relative_to(base/'tree');options=[r/'renderer/switch_videocore'/d/rel for d in ['include','diagnostics','nro32/src']]+[r/'runtime/switch/source'/rel]
   source=next((x for x in options if x.is_file()),None)
   if source and str(source.relative_to(r)) not in checked:
    original=subprocess.check_output(['git','-C',str(r),'show','885e9288:'+str(source.relative_to(r))])
    assert hashlib.sha256(original).hexdigest()==h(q),(dep.name,str(rel))
    checked[str(source.relative_to(r))]=h(q)
# Dereference no src self-link; all project sources copied into one isolated tree.
if not tree.exists():shutil.copytree(base/'tree',tree,symlinks=True,ignore=shutil.ignore_patterns('src'))
if not (tree/'src').exists():(tree/'src').symlink_to('.')
for d in ['include','diagnostics','nro32/src']:shutil.copytree(r/'renderer/switch_videocore'/d,tree,dirs_exist_ok=True)
for f in (r/'runtime/switch/source').glob('*.h'):shutil.copy2(f,tree/f.name)
for f in tree.glob('*.cpp'):f.write_text(f.read_text().replace('../../../runtime/switch/source/',str(r/'runtime/switch/source')+'/'))
names=['src__video_core__texture_cache__image.cpp.o','src__video_core__texture_cache__texture_cache.cpp.o','src__video_core__buffer_cache__buffer.cpp.o']
# New test: formatting, request capture bounds, nested scopes, failed requirements query.
cmd=['c++','-std=c++20','-Wall','-Wextra','-Werror','-I'+str(tree),'-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vma/include','-I/home/icasula/e3-t5-f952-20261123/upstream/externals/vulkan-headers/include',str(r/'tests/t881/diagnostic.cpp'),'-o',str(o/'diagnostic-test')]
subprocess.run(cmd,check=True);subprocess.run([str(o/'diagnostic-test')],check=True);print('PASS new diagnostic test',flush=True)
def build(n):
 c=json.loads((base/(n+'.json')).read_text());c=[x.replace(str(base/'tree'),str(tree)).replace('/home/icasula/e2-t72-all-in-one/runtime',str(r/'runtime')) for x in c]
 c[c.index('-o')+1]=str(o/n);c[c.index('-MF')+1]=str(o/(n+'.d'))
 (o/(n+'.json')).write_text(json.dumps(c,indent=2))
 if not ('--audit-existing' in __import__('sys').argv):
  with (o/(n+'.log')).open('w') as log:subprocess.run(c,stdout=log,stderr=log,check=True)
 deps=(o/(n+'.d')).read_text();assert str(base/'tree') not in deps
 for token in deps.replace(chr(92)+chr(10),' ').split()[1:]:
  q=Path(token)
  if q.is_file() and q.is_relative_to(tree):
   rel=q.relative_to(tree);options=[r/'renderer/switch_videocore'/d/rel for d in ['include','diagnostics','nro32/src']]+[r/'runtime/switch/source'/rel]
   source=next((x for x in options if x.is_file()),None)
   if source:
    expected=source.read_bytes()
    if source.suffix==".cpp" and len(rel.parts)==1:expected=expected.replace(b"../../../runtime/switch/source/",str(r/"runtime/switch/source").encode()+b"/")
    assert hashlib.sha256(expected).hexdigest()==h(q),(n,str(rel))
 print('PASS '+n,flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(build,names))
lib=o/'libshadps4_videocore_sw2.a';shutil.copy2(base/lib.name,lib);subprocess.run([ar,'r',str(lib)]+[str(o/n) for n in names],check=True);subprocess.run([ar,'s',str(lib)],check=True)
oldnames=subprocess.check_output([ar,'t',str(base/lib.name)],text=True).splitlines();newnames=subprocess.check_output([ar,'t',str(lib)],text=True).splitlines();assert oldnames==newnames
for n in names:assert subprocess.check_output([ar,'p',str(lib),n])==(o/n).read_bytes()
# Exact unchanged symbols for the public renderer facade. Existing internal T881
# inline symbols do not extend any exported C ABI or alter shared structures.
def facade(p):
 s=subprocess.check_output([nm,'-g','--defined-only',str(p)],text=True)
 return sorted(l.split()[-1] for l in s.splitlines() if l.split() and l.split()[-1].startswith('lift_vc_'))
assert facade(lib)==facade(base/lib.name)
# Inherited members remain byte-identical; compare streamed extraction once.
import tempfile
with tempfile.TemporaryDirectory(dir=o) as tmp:
 z=Path(tmp);(z/'old').mkdir();(z/'new').mkdir()
 subprocess.run([ar,'x',str(base/lib.name)],cwd=z/'old',check=True);subprocess.run([ar,'x',str(lib)],cwd=z/'new',check=True)
 for n in oldnames:
  if n not in names:assert h(z/'old'/n)==h(z/'new'/n),n
assert b'T881_IMAGE' in subprocess.check_output([ar,'p',str(lib),names[0]])
assert b'T718' in subprocess.check_output([ar,'p',str(lib),names[1]])
receipt=dict(reused_T774=dict(commit='480e4317',evidence='/home/icasula/e3-t718-memory72/tests/t718/evidence/memory72.json',rerun=False),base='885e9288',recovery='474e73ff',prior_delivery=prior,library=str(lib),sha256=h(lib),objects=[dict(path=str(o/n),sha256=h(o/n),command=str(o/(n+'.json')),deps=str(o/(n+'.d'))) for n in names],dependency_hashes=checked,inherited_members_unchanged=len(oldnames)-len(names),facade_symbols_unchanged=True,recipe='python3 tests/t881/build.py',test='PASS diagnostic-test',limits=['No NRO, FTP or physical OOM validation','T774/480e4317 controlled occupancy banks reused without rerun; no GC or synchronization change','At most 32 request observations, omission count; one <=8192 byte preopened fatal SD batch per image OOM including successful recovery','Image requirements query can fail; req_valid is explicit; failed driver admission remains distinct from driver OOM'])
(o/'delivery.json').write_text(json.dumps(receipt,indent=2)+'\n');print('PASS delivery '+h(lib),flush=True)
