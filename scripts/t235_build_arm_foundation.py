#!/usr/bin/env python3
"""Build/test the AArch64 exporter foundation, independently of Vulkan/NVK."""
import argparse,hashlib,json,os,re,struct,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--overlay',type=Path,required=True);p.add_argument('--toolchain-root',type=Path,required=True);a=p.parse_args()
r=Path(__file__).resolve().parents[1];u=Path('/home/icasula/e3-t5-f952-20261123/upstream');a.output.mkdir(exist_ok=False);inc=a.output/'include';(inc/'common').mkdir(parents=True)
# Logging is not linked into this non-Vulkan test; preserve fail-fast assertions.
(inc/'common/assert.h').write_text('#pragma once\n#include <cstdlib>\n#define LOG_DEBUG(...) ((void)0)\n#define ASSERT(x) do { if(!(x)) std::abort(); } while(0)\n#define ASSERT_MSG(x,...) ASSERT(x)\n#define UNREACHABLE() std::abort()\n#define UNREACHABLE_MSG(...) std::abort()\n#define UNIMPLEMENTED() std::abort()\n#define UNIMPLEMENTED_MSG(...) std::abort()\n')
fields=re.findall(r'    (?:u32|bool) (\w+)\s*[;{]',(u/'src/shader_recompiler/profile.h').read_text())
(inc/'t235_profile_layout.inc').write_text(''.join('offsetof(Shader::Profile,'+name+'),\n' for name in fields))
src=a.overlay/'src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp';s=src.read_text();start=s.index('void PersistentSrtInfo::Serialize');end=s.index('void StageSpecialization::Serialize',start);body=s[start:end];assert 'srt.Write(program)' in body and 'walker_func = nullptr' in body
(inc/'t235_srt_serialization.inc').write_text('namespace Shader {\n'+body+'\n}\n')
common=['-std=gnu++23','-O2','-D__SWITCH__','-Wno-attributes','-Wno-invalid-offsetof','-I'+str(inc),'-I'+str(a.overlay/'include'),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(u/'src'),'-I'+str(u/'externals/ext-boost'),'-I'+str(u/'externals/xxhash'),'-I'+str(u/'externals/magic_enum/include'),'-I'+str(u/'externals/spdlog/include'),'-I/home/icasula/e3-t5-f952-20261123/build/_deps/fmt-src/include','-include',str(a.overlay/'include/t8_guest_memory.h')]
tc=a.toolchain_root;std=tc/'usr/aarch64-linux-gnu/include/c++/13';gcc=tc/'usr/lib/gcc-cross/aarch64-linux-gnu/13';exe=a.output/'arm-export'
c=['/usr/bin/aarch64-linux-gnu-gcc','-x','c++','-B'+str(tc/'usr/libexec/gcc-cross/aarch64-linux-gnu/13')+'/', '-isystem',str(std),'-isystem',str(std/'aarch64-linux-gnu'),*common,str(r/'tools/t235_arm_export.cpp'),'-static','-L'+str(gcc),'-lstdc++','-lm','-o',str(exe)]
def run(cmd,log):
 with (a.output/log).open('w') as f:subprocess.run([str(x) for x in cmd],stdout=f,stderr=f,check=True)
run(c,'linux-build.log')
horizon=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++',*common,'-DT235_LAYOUT_ONLY','-mcpu=cortex-a78c+crypto','-c',str(r/'tools/t235_arm_export.cpp'),'-o',str(a.output/'horizon-layout.o')];run(horizon,'horizon-build.log')
run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy','--dump-section','.t235_abi='+str(a.output/'horizon.abi'),str(a.output/'horizon-layout.o')],'objcopy.log')
# Deliberately synthetic zeroed Profile with explicit test label, never advertised as NVK.
identity=(a.overlay/'include/t8_cache_identity.h').read_text().split('#define T8_CACHE_ID "')[1].split('"')[0]
profile=bytearray(64);struct.pack_into('<IIIII',profile,0,1920,1080,32768,0x10600,32)
# Get the real Profile size from the compile-only target ABI record, not a guessed wire size.
layout=struct.unpack('<'+'Q'*((a.output/'horizon.abi').stat().st_size//8),(a.output/'horizon.abi').read_bytes());profile=profile[:layout[3]] if layout[3]<=len(profile) else profile+bytes(layout[3]-len(profile))
header=identity.encode()+b'\0'+bytes(7)+struct.pack('<Q',len(profile));test=a.output/'TEST_ONLY-profile.bin';test.write_bytes(header+profile)
run(['/usr/bin/qemu-aarch64-static',exe,test,a.output/'TEST_ONLY-export'],'qemu.log')
negative=[]
for name,data in [('bad-identity',b'x'*65+test.read_bytes()[65:]),('truncated',test.read_bytes()[:79])]:
 path=a.output/(name+'.bin');path.write_bytes(data)
 with (a.output/(name+'.log')).open('w') as f:code=subprocess.run(['/usr/bin/qemu-aarch64-static',str(exe),str(path),str(a.output/name)],stdout=f,stderr=f).returncode
 assert code==3;negative.append({'case':name,'rc':code})
assert struct.unpack_from('<H',exe.read_bytes(),18)[0]==183
linux=(a.output/'TEST_ONLY-export.abi').read_bytes();horizon_bytes=(a.output/'horizon.abi').read_bytes();same=linux==horizon_bytes
report={'foundation_only':True,'negative':negative,'profile_fields':fields,'srt_format':'u32 flattened_size; u64 word_count; u32 portable opcodes, no machine code','shader_translation':False,'nvk_validated':False,'same_layout':same,'linux_layout':list(struct.unpack('<'+'Q'*(len(linux)//8),linux)),'horizon_layout':list(layout),'source_serialization_sha256':hashlib.sha256(body.encode()).hexdigest(),'exe_sha256':hashlib.sha256(exe.read_bytes()).hexdigest(),'profile_test_sha256':hashlib.sha256(test.read_bytes()).hexdigest(),'commands':[c,horizon]}
(a.output/'result.json').write_text(json.dumps(report,indent=2));assert same,'Linux AArch64 / Horizon layout differs; inspect result.json';assert (a.output/'TEST_ONLY-export.profile').read_bytes()==profile
print('PASS foundation only; not an NVK shader package')
