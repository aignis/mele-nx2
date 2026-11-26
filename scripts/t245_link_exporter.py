#!/usr/bin/env python3
"""Link the no-Vulkan f952 AArch64 exporter with native production serializers."""
import argparse,hashlib,json,subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('build',type=Path);a=p.parse_args();r=Path(__file__).resolve().parents[1];b=a.build;inc=b/'include'
src=Path('/home/icasula/e2-t180-nro18/out/t180/overlay/src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp');s=src.read_text();start=s.index('namespace Shader {');end=s.index('} // namespace Shader',start)+len('} // namespace Shader');shader=s[start:end];a0=s.index('bool LoadShaderMeta(');a1=s.index('void ComputePipelineKey::Serialize',a0);loader=s[a0:a1]
body='namespace Serialization { constexpr u32 ShaderMetaVersion=3; constexpr u32 ShaderBinaryVersion=3; }\nnamespace Vulkan {\n'+loader+'}\n'+shader
(inc/'t245_native_serialization.inc').write_text(body)
support=b/'support.cpp';support.write_text('#include <stdexcept>\nvoid assert_fail_impl(){throw std::runtime_error("f952 assertion");}\n[[noreturn]] void unreachable_impl(){throw std::runtime_error("f952 unreachable");}\n')
t=json.loads((b/'toolchain.json').read_text());flags=t['flags'];compiler=t['compiler'];cmd=[*compiler,*flags,'-DT235_PACKAGE_HOST_TEST','-I'+str(r/'tools'),'-c',str(r/'tools/t245_arm_export.cpp'),'-o',str(b/'exporter.o')]
def run(c,name):
 with (b/name).open('w') as f:subprocess.run(c,stdout=f,stderr=f,check=True)
run(cmd,'exporter-build.log');run([*compiler,*flags,'-c',str(support),'-o',str(b/'support.o')],'support.log')
objects=[str(x) for x in sorted(b.glob('*.o'))];link=['/usr/bin/clang++-19','--target=aarch64-linux-gnu','-static','-Wl,--gc-sections',*objects,'-L'+t['gcc_lib'],'-lstdc++','-lm','-pthread','-o',str(b/'arm-export')];run(link,'link.log')
(b/'export-link.json').write_text(json.dumps({'compile':cmd,'link':link,'variant_header_sha256':hashlib.sha256((r/'renderer/switch_videocore/include/t245_shader_variant.h').read_bytes()).hexdigest(),'serializer_source':str(src),'serializer_fragment_sha256':hashlib.sha256(body.encode()).hexdigest(),'executable_sha256':hashlib.sha256((b/'arm-export').read_bytes()).hexdigest(),'objects':[{ 'file':x,'sha256':hashlib.sha256(Path(x).read_bytes()).hexdigest()} for x in objects]},indent=2));print('LINK PASS')
