#!/usr/bin/env python3
from pathlib import Path
import json,hashlib,subprocess,shutil
r=Path(__file__).resolve().parents[1];o=r/'out/t69';dst=o/'library';dst.mkdir(parents=True,exist_ok=True)
e=Path('/home/icasula/e1-t718-safe-recovery');d=json.loads((e/'out/t718/delivery.json').read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert d['commit'].startswith('474e73ff') and d['base']=='a7bf8a98' and d['status']=='PASS'
base=Path('/home/icasula/e2-t705-nro67-global-gate/out/t67/library/libshadps4_videocore_sw2.a');lib=dst/base.name;shutil.copy2(base,lib)
# No shared ABI header changed relative to exact NRO67.
changed=subprocess.check_output(['git','diff','--name-only','a7bf8a98..HEAD'],cwd=r,text=True).splitlines()
assert not any(x.endswith('.h') and x!='renderer/switch_videocore/diagnostics/t718_image_recovery.h' for x in changed)
checked={}
previous=json.loads(Path('/home/icasula/e2-t705-nro67-global-gate/out/t67/dependency-audit.json').read_text())
for rel,h in previous['tree_headers'].items():
 q=e/'out/t718/switch/tree'/rel
 if q.is_file():assert sha(q)==h,rel;checked[rel]=h

for row in d['objects']:
 p=Path(row['object']);assert sha(p)==row['sha256']
 deps=Path(row['deps']).read_text().replace('\\\n',' ').split()[1:]
 tree=e/'out/t718/switch/tree'
 for token in deps:
  q=Path(token)
  if not q.is_file():continue
  if q.is_relative_to(tree):
   rel=q.relative_to(tree); candidates=[r/'renderer/switch_videocore/nro32/src'/rel,r/'renderer/switch_videocore/include'/rel,r/'renderer/switch_videocore/diagnostics'/rel]
   if str(rel).startswith('src/'):candidates.insert(0,r/'renderer/switch_videocore/nro32'/rel)
   match=next((x for x in candidates if x.is_file()),None)
   if match:assert sha(q)==sha(match),str(rel);checked[str(rel)]=sha(q)
  elif q.is_relative_to(e) and q.is_relative_to(e/'runtime'):
   assert sha(q)==sha(r/q.relative_to(e));checked[str(q.relative_to(e))]=sha(q)
 shutil.copy2(p,dst/p.name)
# Replace the complete pair before any link.
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','r',str(lib)]+[str(dst/Path(x['object']).name) for x in d['objects']],check=True)
for row in d['objects']:
 b=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','p',str(lib),Path(row['object']).name]);assert hashlib.sha256(b).hexdigest()==row['sha256']
bank=json.loads((e/'out/t718/bank.json').read_text());assert bank['status']=='PASS' and len(bank['runs'])==10
(o/'reused-e1.json').write_text(json.dumps(dict(delivery=d,bank=bank),indent=2))
(o/'dependency-audit.json').write_text(json.dumps(dict(status='PASS',repository_inputs_identical=len(checked),inputs=checked,shared_ABI_headers_unchanged=True),indent=2))
(o/'library.json').write_text(json.dumps(dict(base=str(base),base_sha256=sha(base),path=str(lib),sha256=sha(lib),members=d['objects']),indent=2))
print('PASS paired objects, dependencies, unchanged ABI, ten reused Vulkan/VMA cases')
