"""Compile only changed Switch units with generated receipts, without linking an NRO."""
from pathlib import Path
import subprocess,sys,json,tarfile,io,shutil
repo=Path('/mnt/v/masseffect/me1-sw2');g=['git','--git-dir='+str(repo/'.git')]
c=subprocess.check_output(g+['rev-parse',sys.argv[1]],text=True).strip()
sink_only=False
base='t3192-switch'
b=Path('/tmp/me1-build')/base;r=b/'source';o=repo/'out/t3192-build';r.mkdir(parents=True,exist_ok=True);o.mkdir(parents=True,exist_ok=True)
remote=subprocess.check_output(g+['ls-remote','origin','refs/heads/e1/t3192-frame-coverage'],text=True).strip();assert remote.split()[0]==c
for path in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(path).free>40*1024**3
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(g+['archive',c,'renderer/base133','renderer/switch_videocore','runtime/switch/source','runtime/bare','runtime/switch/profiler','scripts/t3018','scripts/t2538','scripts/t1987','metadata/tasks/T2538/recipe.json']))) as t:t.extractall(r,filter='data')
for path in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=r/'header-overlay'/path;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(r/'renderer/base133/base'/path,p)
recipe=json.loads((r/'metadata/tasks/T2538/recipe.json').read_text());templates=recipe['units'];units=[]
paths=[('src__video_core__amdgpu__liverpool.cpp.o','renderer/base133/layers/09/liverpool.cpp'),('src__video_core__renderer_vulkan__vk_rasterizer.cpp.o','renderer/base133/layers/01/vk_rasterizer.cpp'),('src__video_core__renderer_vulkan__vk_graphics_pipeline.cpp.o','renderer/base133/base/video_core/renderer_vulkan/vk_graphics_pipeline.cpp'),('src__video_core__renderer_vulkan__vk_compute_pipeline.cpp.o','renderer/base133/base/video_core/renderer_vulkan/vk_compute_pipeline.cpp'),('t3039_cpu_sample.o','runtime/switch/source/t2736/cpu_sample.cpp'),('r0v3_capture.o','runtime/switch/source/t2736/capture.cpp'),('t3018_profile.o','runtime/switch/source/t2736/profile.cpp')]
paths=[('t3187_frame.o','runtime/switch/source/t3187_frame.cpp')]
for name,path in paths:
 cmd=[s.replace('/tmp/me1-build/t2538',str(b)) for s in templates[1 if 'liverpool' in path else 0]['command']]
 for flag,val in [('-c',str(r/path)),('-o',str(b/'objects'/name)),('-MF',str(b/'objects'/(name+'.d')))]:cmd[cmd.index(flag)+1]=val
 for flag in ['-o','-MF']:Path(cmd[cmd.index(flag)+1]).parent.mkdir(parents=True,exist_ok=True)
 cmd.insert(cmd.index('-c'),'-I'+str(r/'renderer/base133/layers/00'));cmd.insert(cmd.index('-c'),'-I'+str(r/'renderer/base133/layers/07'));cmd.insert(cmd.index('-c'),'-I/home/icasula/e3-t5-f952-20261123/upstream/src');cmd.insert(1,'-DR0V3_SOURCE_COMMIT="'+c+'"');units.append(dict(unit=name,command=cmd))
for name in ['lift_threads.o','lift_vc_pthread_stack.o','lift_2c0.o','lift_job_memory.o','lift_audio_sw2.o','lift_sync.o','lift_terminal_record.o','lift_overlay.o','lift_nro_io.o']:
 old=json.loads((repo/'out/t2309-f3/lift_threads.o.receipt.json').read_text())
 cmd=[s.replace('/mnt/v/masseffect/me1-sw2/out/t2309-f3/source',str(r)).replace('/tmp/me1-build/t2309',str(b)) for s in old['command']]
 for flag,val in [('-c',str(r/'runtime/switch/source'/name.replace('.o','.c'))),('-o',str(b/'objects'/name)),('-MF',str(b/'objects'/(name+'.d')))]:cmd[cmd.index(flag)+1]=val
 units.append(dict(unit=name,command=cmd))
if len(sys.argv)>2:units=[u for u in units if u['unit'] in sys.argv[2:]]
recipe.update(task='T3187',source_commit=c,source_repo=str(repo),units=units,remote=remote)
(o/'recipe.json').write_text(json.dumps(recipe,indent=2))
s=(r/'scripts/t2538/build.py').read_text().replace('T3187','T3192').replace('out/t2538',o.relative_to(repo).as_posix()).replace('/tmp/me1-build/t2538',str(b));exec(compile(s,'t3018-build','exec'))
