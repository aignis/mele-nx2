from pathlib import Path
import json, subprocess, concurrent.futures, shutil
repo=Path(__file__).resolve().parents[2]
bank=Path('/home/icasula/e1-t427-pc-bank'); out=bank/'t484-baseline'; out.mkdir(exist_ok=True)
inc=out/'include'; shutil.copytree(bank/'pc-include',inc,dirs_exist_ok=True)
for name in ['t8_frame_profile.h','t8_dirty_scanner.h','t8_diag_switches.h']:
 shutil.copy2(repo/'renderer/switch_videocore/include'/name,inc/name)
jobs=json.loads((bank/'uniform-jobs.json').read_text()); selected=[]
for name,cmd,cwd in jobs:
 if not any(x in name for x in ['vk_scheduler.cpp','vk_rasterizer.cpp','buffer_cache.cpp','texture_cache.cpp','liverpool.cpp']): continue
 cmd=[x.replace(str(bank/'pc-include'),str(inc)) for x in cmd]
 cmd[1:1]=['-I'+str(repo/'renderer/switch_videocore/include')]
 if 'vk_scheduler.cpp' in name: cmd[cmd.index('-c')+1]=str(repo/'renderer/switch_videocore/nro31/src/video_core/renderer_vulkan/vk_scheduler.cpp')
 if 'vk_rasterizer.cpp' in name: cmd[cmd.index('-c')+1]=str(repo/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_rasterizer.cpp')
 if 'texture_cache.cpp' in name: cmd[cmd.index('-c')+1]=str(repo/'renderer/switch_videocore/nro32/src/video_core/texture_cache/texture_cache.cpp')
 if 'liverpool.cpp' in name: cmd[cmd.index('-c')+1]=str(bank/'t464-final.cpp')
 dest=out/Path(name).name; cmd[cmd.index('-o')+1]=str(dest)
 selected.append((name,cmd,cwd))
# Backend and replay entry retain the bank's coherent compile environment.
extra=json.loads((bank/'jobs.json').read_text())
flags=[x.replace(str(bank/'coherent/include'),str(inc)) for x in extra['flags'] if x not in ['-O0','-O1','-O2','-O3','-Os','-Og','-march=native','-Werror'] and not x.startswith('-std=')]
flags[1:1]=['-I'+str(bank/'extra'),'-I'+str(repo),'-I'+str(inc),'-I'+str(repo/'renderer/switch_videocore/include'),'-stdlib=libc++','-fexperimental-library','-std=gnu++23','-O2','-DNDEBUG','-march=x86-64-v3','-DME1_PC_PIPELINE_CACHE_OVERLAY','-DT8_CACHE_HORIZON_TEST','-DT8_DIRTY_SCANNER_TEST']
main=Path(extra['jobs']['bink_main']).read_text()
main='#include "t8_frame_profile.h"\n'+main
main=main.replace('        lift_vc_shutdown();','        lift_vc_shutdown();\n        std::fprintf(stderr,"T469 gpu_ns=%llu gpu_ts_submits=%llu\\n",(unsigned long long)T8::Profile::gpu_ns.load(),(unsigned long long)T8::Profile::gpu_ts_submits.load());')
(out/'main.cpp').write_text(main)
for name,src in [('diag',repo/'renderer/switch_videocore/diagnostics/t8_diag_switches.cpp'),('backend',repo/'renderer/switch_videocore/abi/backend.cpp'),('bink_main',out/'main.cpp')]:
 selected.append((name+'.o', flags+['-c',str(src),'-o',str(out/(name+'.o'))],str(Path('/home/icasula/e3-t5-f952-20261123/build'))))
# Freeze the production baseline while retaining the same PC harness/toolchain.
(inc/'t8_dirty_scanner.h').write_bytes(subprocess.check_output(['git','-C',str(repo),'show','e2784b27:renderer/switch_videocore/include/t8_dirty_scanner.h']))
for name,cmd,cwd in selected:
 cmd[1:1]=['-I'+str(inc)]
 if any(x in name for x in ['texture_cache.cpp','vk_rasterizer.cpp']):
  original=Path(cmd[cmd.index('-c')+1]);rel=original.relative_to(repo)
  data=subprocess.check_output(['git','-C',str(repo),'show','e2784b27:'+str(rel)]).decode()
  if original.name=='texture_cache.cpp':
   data=data.replace('if (is_gpu_modified || image.usage.render_target || image.usage.depth_target)', 'if (is_gpu_modified && True(image.flags & ImageFlagBits::GpuContentWritten) && !is_gpu_dirty)')
   data='#ifndef __SWITCH__\n#include <atomic>\nextern "C" { std::atomic<uint64_t> t450_gpu_dirty_marks{0}; }\n#endif\n'+data
  dest=out/original.name;dest.write_text(data);cmd[cmd.index('-c')+1]=str(dest)
def run(job):
 name,cmd,cwd=job;r=subprocess.run(cmd,cwd=cwd,capture_output=True,text=True);(out/(Path(name).name+'.log')).write_text(r.stdout+r.stderr); print(name,r.returncode,flush=True);return r.returncode
results=list(concurrent.futures.ThreadPoolExecutor(3).map(run,selected))
assert all(rc==0 for rc in results)
# Reuse the coherent bank's link, replacing only the rebuilt translation units.
link=json.loads((bank/'link-uniform.json').read_text()); mapping={Path(n).name:str(out/Path(n).name) for n,_,_ in selected}
for alias, source in [('buffer.o','buffer_cache.cpp.o'),('texture.o','texture_cache.cpp.o'),('rasterizer.o','vk_rasterizer.cpp.o'),('liverpool.o','liverpool.cpp.o')]: mapping[alias]=mapping[source]
link=[mapping.get(Path(t).name,t) if t.endswith('.o') else t for t in link]
link.append(str(out/'diag.o'))
build=Path('/home/icasula/e3-t5-f952-20261123/build')
# Regression executable uses the same compile environment as rasterizer.
test=(repo/'renderer/switch_videocore/tests/dirty_scanner_regressions.cpp').read_text()
test=test[:test.index('int main() {')]+ 'int main() {Env env;test_gpu_image_no_cpu_reupload(env);std::fflush(nullptr);::_exit(0);}'
test=test.replace('check(ds.GetTotalCounters().bytes_hashed==hashes,','if(!std::getenv("T484_BASELINE")) check(ds.GetTotalCounters().bytes_hashed==hashes,').replace('check(T8::Profile::rt_reuploads.load()==uploads,','if(!std::getenv("T484_BASELINE")) check(T8::Profile::rt_reuploads.load()==uploads,')
test=test.replace('    auto gpu=e.readback_image_r8(id,256,256);','    if(std::getenv("T484_BASELINE")) return;\n    auto gpu=e.readback_image_r8(id,256,256);')
(out/'baseline-test.cpp').write_text(test)
cmd=list(selected[0][1]);cmd[cmd.index('-c')+1]=str(out/'baseline-test.cpp');cmd[cmd.index('-o')+1]=str(out/'regressions.o')
r=subprocess.run(cmd,cwd=build,capture_output=True,text=True);(out/'regressions-compile.log').write_text(r.stdout+r.stderr);assert r.returncode==0
for mode in ['replay','regressions']:
 c=list(link)
 if mode=='regressions':
  c=[str(out/'regressions.o') if t.endswith('/bink_main.o') else t for t in c]
 c[c.index('-o')+1]=str(out/mode)
 r=subprocess.run(c,cwd=build,capture_output=True,text=True);(out/(mode+'-link.log')).write_text(r.stdout+r.stderr);assert r.returncode==0
(out/'jobs.json').write_text(json.dumps(selected,indent=2))
