"""Audit T855 compile commands before starting the one authorized replay."""
from pathlib import Path
import json,re
root=Path(__file__).resolve().parents[2];out=root/'out/t854'
commands=json.loads((out/'build-top/compile_commands.json').read_text())
recipe=json.loads((out/'recipe.json').read_text());target=[];foreign=[]
for row in commands:
 cmd=row['command']; is_target=bool(re.search(r'CMakeFiles[/\\]shadps4.dir',cmd))
 macro=bool(re.search(r'[/\-]DME1_PC_GUEST_ARENA=1\b',cmd))
 if is_target:
  assert macro,row['file']
  f=row['file'].replace('\\','/')
  if re.search(r'(video_core|shader_recompiler)/.*[.]cpp$',f) or f.endswith(('/main.cpp','/backend.cpp')):assert 'T854_RENDER_TRANSLATION_UNIT=1' in cmd,f
  target.append(row)
 else:
  assert not macro,row['file'];foreign.append(row)
files=[r['file'].replace('\\','/') for r in target]
for rel in recipe['overlay_sources']:
 assert sum(f.endswith('/out/t854/src/'+rel) for f in files)==1,rel
 assert not any(f.endswith('/out/t772/upstream/src/'+rel) for f in files),rel
assert len(recipe['overlay_sources'])==8
result={'bank':'PC with Switch shim','target_TUs_with_macro':len(target),'dependency_TUs_without_macro':len(foreign),'replaced_sources':recipe['overlay_sources'],'original_page_manager':False}
(out/'compile-audit.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
