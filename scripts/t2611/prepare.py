"""Freeze coherent F4-derived candidate; enumerate layout consumers and prepare replacement recipes.
Usage: prepare.py GIT_DIR COMMIT OUTPUT_DIR
No compile, link or upload. Rebuild every selected member before archive substitution.
"""
from pathlib import Path
import subprocess,sys,json,tarfile,io,shutil
G=['git','--git-dir='+sys.argv[1]];commit=subprocess.check_output(G+['rev-parse',sys.argv[2]],text=True).strip()
o=Path(sys.argv[3]);o.mkdir(parents=True,exist_ok=True);w=Path('/mnt/v/masseffect/me1-sw2/out/t2611/work');r=w/'source';r.mkdir(parents=True,exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',commit,'renderer/base133','scripts/t1987']))) as t:t.extractall(r,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=r/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(r/'renderer/base133/base'/gp,p)
scan=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1958-rebuild/final-unit-results.json').read_text())['units']
changed=['video_core/texture_cache/image.h','video_core/texture_cache/sampler.h','video_core/texture_cache/texture_cache.h','video_core/renderer_vulkan/vk_rasterizer.h']
wanted={x['member'] for x in scan if x['group']=='renderer' and any(any(z.endswith(h) for h in changed) for z in x['compiler_dependency_paths'])}
old=json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t2562/recipe.json').read_text());known={x['unit']:x['command'] for x in old['units']}
template=known['src__video_core__texture_cache__texture_cache.cpp.o'];units=[]
for name in sorted(wanted):
 cmd=[v.replace('/tmp/me1-build/t2562',str(w)) for v in known.get(name,template)]
 if name not in known:
  filename=name.split('__')[-1][:-2]
  # Match include-layer precedence of the coherent F4 archive.
  matches=sorted((r/'renderer/base133/layers').rglob(filename))
  src=matches[0] if matches else r/'renderer/base133/base'/name.removeprefix('src__').removesuffix('.o').replace('__','/')
  assert src.is_file(),(name,src)
  cmd[cmd.index('-c')+1]=str(src)
 for flag in ['-o','-MF']:
  cmd[cmd.index(flag)+1]=str(w/'objects'/(name+('.d' if flag=='-MF' else '')))
  Path(cmd[cmd.index(flag)+1]).parent.mkdir(parents=True,exist_ok=True)
 # Override historical fallback headers with the coherent archive include stack.
 prefix=[v.replace('/tmp/me1-build/t2562',str(w)) for v in known['backend.cpp.o'] if v.startswith('-I/tmp/me1-build/t2562/source/')]
 cmd=[v.replace('/home/icasula/e2-t72-all-in-one/out/t72/library/tree/t8_guest_memory.h',str(r/'renderer/base133/layers/02/t8_guest_memory.h')) for v in [cmd[0],*prefix,*cmd[1:]]]
 units.append(dict(unit=name,command=cmd))
recipe=dict(task='T2611',source_repo=sys.argv[1].removesuffix('/.git'),source_commit=commit,baseline='506238816c9fae32768354fa0b1a5591f562cff0',units=units,changed_headers=changed,composition=['Compile ALL listed units from this one frozen revision with generated provenance receipts; rediscover depfiles before compile.','Replace matching members in the F4 187-member archive, not in flip/V1. Retain all other members by hash with partial provenance.','Do not mix T2562 pre-LRU objects with this image/sampler layout. Final NRO requires QEMU/check_nro/ISA/review and physical validation.'],status='RECIPE_ONLY_NOT_COMPILED')
(o/'recipe.json').write_text(json.dumps(recipe,indent=2)+'\n');print('Prepared',len(units),'coherent layout consumers:',[x['unit'] for x in units])
# Syntax-check the complete production Switch texture cache, instantiate image/sampler pools.
cmd=next(x['command'] for x in units if x['unit']=='src__video_core__texture_cache__texture_cache.cpp.o').copy()
for flag in ['-o','-MF']:
 i=cmd.index(flag);del cmd[i:i+2]
cmd.remove('-MD');cmd[cmd.index('-c')]='-fsyntax-only'
p=subprocess.run(cmd,capture_output=True,text=True,timeout=120)
(o/'syntax.log').write_text(p.stdout+p.stderr)
(o/'syntax.json').write_text(json.dumps(dict(command=cmd,returncode=p.returncode,source_commit=commit),indent=2)+'\n')
assert p.returncode==0,p.stderr[-5000:]
print('PASS production Switch texture-cache syntax')
