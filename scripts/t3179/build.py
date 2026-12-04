"""Compile only changed Switch units with generated receipts, without linking an NRO."""
from pathlib import Path
import subprocess,sys,json,tarfile,io,shutil
repo=Path('/mnt/v/masseffect/me1-sw2');g=['git','--git-dir='+str(repo/'.git')]
c=subprocess.check_output(g+['rev-parse',sys.argv[1]],text=True).strip()
sink_only=False
base='t3179-switch'
b=Path('/tmp/me1-build')/base;r=b/'source';o=repo/'out/t3179';r.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
remote=subprocess.check_output(g+['ls-remote','origin','refs/heads/entrega/3179-capture-composition'],text=True).strip();assert remote.split()[0]==c
for path in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(path).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',c,'renderer/base133','renderer/switch_videocore/diagnostics','runtime/switch/source','runtime/switch/profiler','runtime/bare','scripts/t3018','scripts/t2538','scripts/t1987','metadata/tasks/T2538/recipe.json']))) as t:t.extractall(r,filter='data')
for path in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=r/'header-overlay'/path;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(r/'renderer/base133/base'/path,p)
recipe=json.loads((r/'metadata/tasks/T2538/recipe.json').read_text());templates=recipe['units'];units=[]
paths=[('t3039_cpu_sample.o','runtime/switch/source/t2736/cpu_sample.cpp'),('r0v3_capture.o','runtime/switch/source/t2736/capture.cpp'),('t3018_profile.o','runtime/switch/source/t2736/profile.cpp'),('src__video_core__amdgpu__liverpool.cpp.o','renderer/base133/layers/09/liverpool.cpp'),('src__video_core__renderer_vulkan__vk_rasterizer.cpp.o','renderer/base133/layers/01/vk_rasterizer.cpp'),('src__video_core__texture_cache__texture_cache.cpp.o','renderer/base133/layers/01/texture_cache.cpp'),('src__video_core__buffer_cache__buffer_cache.cpp.o','renderer/base133/layers/01/buffer_cache.cpp'),('src__video_core__renderer_vulkan__vk_scheduler.cpp.o','renderer/base133/layers/10/vk_scheduler.cpp'),('backend.cpp.o','renderer/base133/layers/01/backend.cpp'),('t3161_joint.o','runtime/switch/source/t3161_joint.cpp')]


for name,path in paths:
 cmd=[s.replace('/tmp/me1-build/t2538',str(b)) for s in templates[1 if 'liverpool' in path else 0]['command']]
 for flag,val in [('-c',str(r/path)),('-o',str(b/'objects'/name)),('-MF',str(b/'objects'/(name+'.d')))]:cmd[cmd.index(flag)+1]=val
 for flag in ['-o','-MF']:Path(cmd[cmd.index(flag)+1]).parent.mkdir(parents=True,exist_ok=True)
 cmd.insert(cmd.index('-c'),'-I'+str(r/'runtime/switch/source'));cmd.insert(cmd.index('-c'),'-I'+str(r/'renderer/switch_videocore/diagnostics'));cmd.insert(cmd.index('-c'),'-I'+str(r/'renderer/base133/layers/00'));cmd.insert(cmd.index('-c'),'-I'+str(r/'renderer/base133/layers/07'));cmd.insert(cmd.index('-c'),'-I/home/icasula/e3-t5-f952-20261123/upstream/src');cmd.insert(1,'-DR0V3_SOURCE_COMMIT="'+c+'"');units.append(dict(unit=name,command=cmd))
# Runtime units inherit the exact accepted Switch runtime compiler configuration.
ctemplate=json.loads((repo/'out/t2278-menu/lift_overlay.compile.json').read_text())['command']
for name in ['lift_capture_context','lift_capture_exit','lift_overlay','lift_session','lift_nro_io','runtime_lift','lift_calibration','lift_scene_observe','lift_scene_switch']:
 path='runtime/switch/source/'+name+'.c';obj=name+'.o';paths.append((obj,path))
 cmd=[v.replace('/mnt/v/masseffect/me1-sw2/out/t2278-menu/source',str(r)) for v in ctemplate]
 for flag,val in [('-c',str(r/path)),('-o',str(b/'objects'/obj)),('-MF',str(b/'objects'/(obj+'.d')))]:cmd[cmd.index(flag)+1]=val
 cmd.insert(1,'-I'+str(r/'runtime/switch/source/t2736'));cmd.insert(1,'-I'+str(repo/'out/t2734'));cmd.insert(1,'-I'+str(r/'runtime/switch/source'))
 units.append(dict(unit=obj,command=cmd))
resume='--remaining' in sys.argv
oldrows=[]
if resume:
 for name,path in paths:
  obj=o/name;receipt=o/(name+'.receipt.json')
  if not obj.exists() or not receipt.exists():continue
  rec=json.loads(receipt.read_text())
  if rec['compile_returncode']!=0:continue
  import hashlib
  sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
  if not all(sha(x['local_path'])==x['sha256_after']==x['git_blob_sha256'] for x in rec['sources']+rec['headers']):continue
  oldrows.append(dict(member=name,path=str(obj),sha256=sha(obj),receipt=str(receipt),receipt_sha256=sha(receipt),source=str(r/path),source_sha256=sha(r/path)))
 units=[u for u in units if u['unit'] not in {x['member'] for x in oldrows}]
recipe.update(task='T3179',source_commit=c,source_repo=str(repo),units=units,remote=remote)
(o/'recipe.json').write_text(json.dumps(recipe,indent=2))
s=(r/'scripts/t2538/build.py').read_text().replace('out/t2538',o.relative_to(repo).as_posix()).replace('/tmp/me1-build/t2538',str(b));exec(compile(s,'t3018-build','exec'))

if oldrows:
 manifest=json.loads((o/'objects.json').read_text());manifest['objects']=oldrows+manifest['objects'];manifest['source_commits']=sorted({json.loads(Path(row['receipt']).read_text())['sources'][0]['commit'] for row in manifest['objects']});(o/'objects.json').write_text(json.dumps(manifest,indent=2))
