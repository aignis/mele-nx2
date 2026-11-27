from pathlib import Path
import subprocess,sys,shutil,json
r=Path(__file__).resolve().parents[2];sys.path.insert(0,str(r/'scripts'));from t588_srt_format import archive
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=False);inc=out/'include';(inc/'common').mkdir(parents=True)
b=Path('/home/icasula/e1-t427-pc-bank');u=Path('/home/icasula/e3-t5-f952-20261123/upstream')
(inc/'common/serdes.h').write_text(archive((b/'pc-include/common/serdes.h').read_text()))
(inc/'common/assert.h').write_text('#pragma once\n#include <cstdlib>\n#define ASSERT(x) do {if(!(x))std::abort();}while(0)\n#define ASSERT_MSG(x,...) ASSERT(x)\n#define UNREACHABLE() std::abort()\n')
cmd=['clang++-19','-stdlib=libc++','-std=c++23','-O1','-g','-fsanitize=address,undefined','-DME1_PC_PIPELINE_CACHE_OVERLAY','-I'+str(inc),'-I'+str(r/'renderer/switch_videocore/include'),'-I'+str(b/'pc-include'),'-I'+str(u/'src'),'-I'+str(u/'externals/ext-boost'),str(r/'tests/t588/srt.cpp'),'-o',str(out/'srt')]
def run(c,log):
 with (out/log).open('w') as f:p=subprocess.run(c,stdout=f,stderr=f,timeout=60)
 assert p.returncode==0,str(out/log)
run(cmd,'build.log');run([str(out/'srt')],'negative.log');run([str(out/'srt'),'write',str(out/'wire.bin')],'write.log');run([str(out/'srt'),'read',str(out/'wire.bin')],'read.log')
# Exercise the actual version gate with old native bytes, before any resource parser.
source=(r/'renderer/switch_videocore/nro32/src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp').read_text();begin=source.index('bool LoadShaderMeta(');start=source.index('{',begin);depth=1;end=start+1
while depth:
 if source[end]=='{':depth+=1
 elif source[end]=='}':depth-=1
 end+=1
body=source[begin:end]
pre=r"""
#include <optional>
#include <cstdio>
#include <cstring>
#include <cassert>
#include "common/serdes.h"
static int calls=0;
namespace Serialization {constexpr u32 ShaderMetaVersion=479,ShaderBinaryVersion=479;}
namespace Shader {
namespace Gcn {struct FetchShaderData{};}
struct Info {u64 pgm_hash{};bool Deserialize(Serialization::Archive&){++calls;return false;}};
struct StageSpecialization {std::optional<Gcn::FetchShaderData> fetch_shader_data;bool Deserialize(Serialization::Archive&){++calls;return false;}};
}
u64 HashCombine(u64,u64){return 0;}
namespace Vulkan {
"""
post=r"""
}
int main(){for(auto version: {478u,0u,477u}){std::vector<u8> data(4096,0xaa);std::memcpy(data.data(),&version,4);Serialization::Archive a{std::move(data)};Shader::Info info;Shader::StageSpecialization spec;std::optional<Shader::Gcn::FetchShaderData> fetch;size_t permutation=0;assert(!Vulkan::LoadShaderMeta(a,info,fetch,spec,permutation));assert(!calls);}puts("OLD_NATIVE_VERSION_GATE_PASS no_resource_deserialization");}
"""
(out/'old.cpp').write_text(pre+body+post);oldcmd=list(cmd);oldcmd[oldcmd.index(str(r/'tests/t588/srt.cpp'))]=str(out/'old.cpp');oldcmd[-1]=str(out/'old');run(oldcmd,'old-build.log');run([str(out/'old')],'old-version.log')
(out/'result.json').write_text(json.dumps({'negative':'PASS ASan/UBSan','old_native_gate':'PASS old version rejected before resource deserialization','PC_to_PC':'PASS separate processes','wire_bytes':(out/'wire.bin').stat().st_size,'canonical_source':'renderer/switch_videocore/include/t235_srt_serialization.inc','command':cmd},indent=2));print('SRT_NEGATIVE_AND_PC_TO_PC_PASS')
