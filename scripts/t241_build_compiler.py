#!/usr/bin/env python3
"""Cross-build the exact f952 translator/emitter without a Vulkan device."""
import argparse,concurrent.futures,hashlib,json,shlex,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--jobs',type=int,default=1);a=p.parse_args();r=Path(__file__).resolve().parents[1];u=Path('/home/icasula/e3-t5-f952-20261123/upstream');ov=Path('/home/icasula/e2-t180-nro18/out/t180/overlay');tc=Path('/home/icasula/e3-t235-arm-toolchain/root');a.output.mkdir(exist_ok=True);inc=a.output/'include';(inc/'common/logging').mkdir(parents=True,exist_ok=True)
# Replace only host log dispatch; compilation assertions remain fail-fast.
(inc/'common/logging/log.h').write_text('#pragma once\n#include <fmt/format.h>\n#include <mutex>\n'+''.join('#define LOG_'+x+'(...) ((void)0)\n' for x in ['TRACE','DEBUG','INFO','WARNING','ERROR','CRITICAL']))
std=tc/'usr/aarch64-linux-gnu/include/c++/13';gcc=tc/'usr/lib/gcc-cross/aarch64-linux-gnu/13';
flags=['-std=gnu++23','-O2','-g0','-D__SWITCH__','-DNDEBUG','-DFMT_HEADER_ONLY','-DSPDLOG_HEADER_ONLY','-Wno-attributes','-ffunction-sections','-fdata-sections','-I'+str(inc),'-I'+str(ov/'include'),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(u/'src'),'-I'+str(u),'-I'+str(u/'externals/ext-boost'),'-I'+str(u/'externals/xxhash'),'-I'+str(u/'externals/magic_enum/include'),'-I'+str(u/'externals/spdlog/include'),'-I/home/icasula/e3-t5-f952-20261123/build/_deps/fmt-src/include','-I'+str(u/'externals/robin-map/include'),'-I'+str(u/'externals/sirit/include'),'-I'+str(u/'externals/sirit/src'),'-I'+str(u/'externals/sirit/externals/SPIRV-Headers/include'),'-include',str(ov/'include/t8_guest_memory.h')]
compiler=['/usr/bin/clang++-19','--target=aarch64-linux-gnu','-x','c++', '-isystem',str(std),'-isystem',str(std/'aarch64-linux-gnu')]
rows=json.loads(Path('/home/icasula/e3-t5-f952-20261123/build/compile_commands.json').read_text());units=[]
for row in rows:
 src=Path(row['file']);name=str(src.relative_to(u)) if src.is_relative_to(u) else ''
 if not ('/shader_recompiler/' in name or '/sirit/src/' in name or name=='src/video_core/amdgpu/pixel_format.cpp'):continue
 patched=ov/src.relative_to(u) if src.is_relative_to(u) else src
 if patched.exists():src=patched
 obj=a.output/(name.replace('/','__')+'.o');units.append((src,obj))
def build(row):
 src,obj=row;cmd=[*compiler,*flags,'-c',str(src),'-o',str(obj)];log=obj.with_suffix('.log')
 if obj.exists() and obj.with_suffix('.clang19').exists():return {'source':str(src),'object':str(obj),'cached':True}
 with log.open('w') as f:code=subprocess.run(cmd,stdout=f,stderr=f).returncode
 if code==0:obj.with_suffix('.clang19').write_text('CI clang19\n')
 return {'source':str(src),'object':str(obj),'rc':code,'command':cmd,'source_sha256':hashlib.sha256(src.read_bytes()).hexdigest()}
with concurrent.futures.ThreadPoolExecutor(max_workers=a.jobs) as pool:result=list(pool.map(build,units))
(a.output/'compile-results.json').write_text(json.dumps(result,indent=2));fail=[x for x in result if x.get('rc',0)];print('units',len(result),'failed',len(fail));print('\n'.join(x['source'] for x in fail));
(a.output/'toolchain.json').write_text(json.dumps({'compiler':compiler,'flags':flags,'gcc_lib':str(gcc)},indent=2));raise SystemExit(bool(fail))
