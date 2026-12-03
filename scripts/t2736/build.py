"""Freeze an explicit pushed source; compile renderer hook objects + isolated sink; no link/FTP."""
from pathlib import Path
import subprocess,sys,json,tarfile,io,shutil,hashlib
repo=Path('/mnt/v/masseffect/me1-sw2');G=['git','-C',str(repo)];C=subprocess.check_output(G+['rev-parse',sys.argv[1]],text=True).strip();remote=subprocess.check_output(G+['ls-remote','origin','refs/heads/entrega/2736-cp-temporal-capture'],text=True).strip();assert remote;subprocess.run(G+['merge-base','--is-ancestor',C,remote.split()[0]],check=True)
for p in ['/mnt/c','/mnt/v','/tmp']:assert shutil.disk_usage(p).free>40*1024**3,p
B=Path('/tmp/me1-build/t2736');R=B/'source';O=repo/'out/t2736';R.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
with tarfile.open(fileobj=io.BytesIO(subprocess.check_output(G+['archive',C,'renderer/base133','runtime/switch/source/t2736','scripts/t2736','scripts/t2538','scripts/t1987','metadata/tasks/T2538/recipe.json'])))as t:t.extractall(R,filter='data')
for gp in ['video_core/texture_cache/texture_cache.h','video_core/amdgpu/liverpool.h','video_core/renderer_vulkan/vk_rasterizer.h']:
 p=R/'header-overlay'/gp;p.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(R/'renderer/base133/base'/gp,p)
r=json.loads((R/'metadata/tasks/T2538/recipe.json').read_text());r.update(task='T2736',source_commit=C,compile_remote=remote,baseline=subprocess.check_output(G+['rev-parse','1322890a'],text=True).strip(),changed=subprocess.check_output(G+['diff','--name-only','1322890a',C,'--','renderer/base133'],text=True).splitlines())
for u in r['units']:
 u['command']=[x.replace('/tmp/me1-build/t2538',str(B))for x in u['command']]
 for flag in ['-o','-MF']:Path(u['command'][u['command'].index(flag)+1]).parent.mkdir(parents=True,exist_ok=True)
cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','-std=gnu++23','-O2','-g','-D__SWITCH__','-DR0V3_SOURCE_COMMIT="'+C+'"','-mcpu=cortex-a78c+crypto','-mtp=soft','-fPIE','-ffunction-sections','-fdata-sections','-I'+str(R/'renderer/base133/layers/01'),'-MMD','-MF',str(B/'objects/r0v3_capture.o.d'),'-c',str(R/'runtime/switch/source/t2736/capture.cpp'),'-o',str(B/'objects/r0v3_capture.o')]
r['units'].append(dict(unit='r0v3_capture.o',command=cmd));(O/'recipe.json').write_text(json.dumps(r,indent=2))
s=(R/'scripts/t2538/build.py').read_text().replace('out/t2538','out/t2736').replace('/tmp/me1-build/t2538','/tmp/me1-build/t2736');exec(compile(s,'t2736-build','exec'))
# Preserve source/material for E2 outside temporary storage.
for gp in ['scripts/t2736','runtime/switch/source/t2736']:
 shutil.copytree(R/gp,O/'source'/gp,dirs_exist_ok=True)
subprocess.run(['python3',str(R/'scripts/t2736/test.py'),str(R),str(O)],check=True)
print('PASS targeted Switch objects and extended fixtures; full Vulkan replay NOT accredited')
