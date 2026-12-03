from pathlib import Path
import subprocess,json,time
R=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2536');B=Path('/tmp/me1-build/t2536/full');B.mkdir(parents=True,exist_ok=True)
rows=[]
def run(cmd,name):
 start=time.time()
 with (O/(name+'.log')).open('w') as f:p=subprocess.run(cmd,cwd=R,stdout=f,stderr=subprocess.STDOUT)
 rows.append(dict(name=name,command=cmd,exit=p.returncode,seconds=time.time()-start));(O/'full-build.json').write_text(json.dumps(rows,indent=2));print(name,p.returncode,flush=True)
 if p.returncode:raise SystemExit(p.returncode)
run(['cmake','-S',str(R/'third_party/shadps4_shader'),'-B',str(B/'gcn'),'-G','Ninja','-DCMAKE_C_COMPILER=clang-19','-DCMAKE_CXX_COMPILER=clang++-19','-DGCN_BUILD_TOOLS=OFF','-DGCN_BUILD_MSL=OFF'],'gcn-configure')
run(['cmake','--build',str(B/'gcn'),'-j','4'],'gcn-build')
g=R/'third_party/shadps4_shader';sh=R/'renderer/replay/shadps4'
units=['renderer/replay/shadps4_formats.cpp','renderer/replay/shadps4/video_core/renderer_vulkan/liverpool_to_vk.cpp','renderer/replay/shadps4/common/number_utils.cpp','renderer/replay/shadps4_tiling.cpp','renderer/replay/shadps4_rt.cpp','renderer/replay/shadps4/video_core/amdgpu/tiling.cpp','renderer/replay/me1_replay.cpp']
objs=[]
for i,src in enumerate(units):
 obj=B/(str(i)+'.o');objs.append(str(obj));run(['clang++-19','-std=c++23','-O1','-g','-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0','-I'+str(g/'include'),'-I'+str(g/'src'),'-I'+str(g/'externals/fmt/include'),'-I'+str(g/'externals/magic_enum/include'),'-I'+str(sh),'-I'+str(sh/'common'),'-c',str(R/src),'-o',str(obj)],'full-unit-'+str(i))
run(['clang++-19',*objs,str(B/'gcn/libgcn_recompiler.a'),'-lvulkan','-pthread','-o',str(O/'me1_replay-linux')],'full-link')
