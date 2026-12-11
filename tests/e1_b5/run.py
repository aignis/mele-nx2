
from pathlib import Path
import os,subprocess,json,sys,hashlib
p=Path(__file__).resolve().parents[2];out=Path(sys.argv[1]);out.mkdir(exist_ok=False)
commands=[]
def run(cmd,label,env=None):
 r=subprocess.run(list(map(str,cmd)),cwd=p,env=env,capture_output=True,text=True)
 (out/(label+'.log')).write_text(r.stdout+r.stderr);commands.append(dict(command=list(map(str,cmd)),rc=r.returncode));(out/'commands.json').write_text(json.dumps(commands,indent=2))
 print(label,r.returncode,flush=True)
 if r.returncode:raise SystemExit((r.stdout+r.stderr)[-4000:])
 return r.stdout
run(['g++','-std=c++20','-O2','-pthread','-I'+str(p/'renderer/switch_videocore/include'),p/'tests/e1_b5/queue.cpp','-o',out/'queue'],'queue-build')
run([out/'queue'],'queue-test')
run(['gcc','-O2','-pthread','-I'+str(p/'runtime/switch/source'),p/'tests/e1_b5/bridge_filter.c',p/'runtime/switch/source/lift_render_job.c','-o',out/'bridge-filter'],'bridge-filter-build')
run(['timeout','5',out/'bridge-filter'],'bridge-filter-test')
env=dict(os.environ,T8_OVERLAY_ROOT=str(out),T8_DRAIN_OVERLAY_INPUT=str(p/'scripts/t8_drain_overlay.py'),T8_DRAIN_LIBRARY=str(Path.home()/'e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a'))
run(['python3',p/'scripts/t8_prepare_overlay.py'],'overlay',env)
cfg=json.loads((Path.home()/'e3-t8-videocore-20261123/toolchain-flags.json').read_text())
flags=[('-O2' if x=='-O0' else x).replace(str(Path.home()/'e3-t8-videocore-20261123/include'),str(out/'include')) for x in cfg['flags']]
flags+=['-mno-outline-atomics','-D__SWITCH2__','-include',str(out/'include/t8_guest_memory.h'),'-I'+str(p/'renderer/switch_videocore/include')]
cpp=[p/'renderer/switch_videocore/abi/backend.cpp',p/'renderer/switch_videocore/platform.cpp',out/'src/video_core/amdgpu/liverpool.cpp',out/'src/video_core/renderer_vulkan/vk_scheduler.cpp',out/'src/video_core/renderer_vulkan/vk_rasterizer.cpp',out/'src/video_core/buffer_cache/buffer_cache.cpp',out/'src/video_core/texture_cache/texture_cache.cpp']
objects=[]
for src in cpp:
 obj=out/(src.name+'.o');run([cfg['cc'],*flags,'-c',src,'-o',obj],src.name);objects.append(obj)
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
for name in ['lift_videocore_bridge','lift_audio_sw2','lift_threads','runtime_lift','lift_2c0']:
 obj=out/(name+'.o');run([cc,'-O2','-std=gnu11','-D__SWITCH__','-mcpu=cortex-a78c+crypto','-mtp=soft','-mno-outline-atomics','-fPIE','-I/opt/devkitpro/libounce/include','-I'+str(p/'runtime/switch/source'),'-I'+str(p/'runtime/bare'),'-c',p/('runtime/switch/source/'+name+'.c'),'-o',obj],name);objects.append(obj)
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',out/'touched.a',*objects],'archive-for-audit')
run(['python3',p/'scripts/t8b_audit_switch_tls.py',out/'touched.a',out/'isa.json','--require-clean'],'isa')
(out/'hashes.json').write_text(json.dumps({str(o):hashlib.sha256(o.read_bytes()).hexdigest() for o in objects},indent=2))
