// SPDX-License-Identifier: GPL-3.0-or-later
// Exporter foundation: real f952 layout, profile IO and portable SRT. No shader translation yet.
#include <cstddef>
#include <cstdio>
#include <fstream>
#include <iterator>
#include "shader_recompiler/profile.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/specialization.h"
#include "common/serdes.h"
#include "t8_cache_io.h"
#define ITEM(T) sizeof(T),alignof(T)
#define OFF(T,F) offsetof(T,F)
extern "C" {
__attribute__((used,section(".t235_abi"))) const unsigned long long t235_layout[]={
 1, ITEM(size_t), ITEM(Shader::Profile), ITEM(Shader::RuntimeInfo),
 ITEM(Shader::InfoPersistent), ITEM(Shader::PersistentSrtInfo),
 ITEM(Shader::StageSpecialization), ITEM(Shader::Backend::Bindings),
 ITEM(Shader::BufferResourceList), ITEM(Shader::ImageResourceList),
 ITEM(Shader::SamplerResourceList), ITEM(Shader::FMaskResourceList),
 ITEM(Shader::VsAttribSpecialization), ITEM(Shader::BufferSpecialization),
 ITEM(Shader::ImageSpecialization), ITEM(Shader::FMaskSpecialization),
 ITEM(Shader::SamplerSpecialization), ITEM(Shader::Gcn::FetchShaderData),
 OFF(Shader::InfoPersistent,buffers),OFF(Shader::InfoPersistent,images),
 OFF(Shader::InfoPersistent,samplers),OFF(Shader::InfoPersistent,fmasks),
 OFF(Shader::InfoPersistent,pgm_hash),OFF(Shader::InfoPersistent,stage),
 OFF(Shader::PersistentSrtInfo,program),OFF(Shader::PersistentSrtInfo,flattened_bufsize_dw),
 OFF(Shader::StageSpecialization,start),OFF(Shader::StageSpecialization,runtime_info),
#include "t235_profile_layout.inc"
};
}
#ifndef T235_LAYOUT_ONLY
#include "t235_srt_format.h"
namespace Shader {
#include "t235_srt_serialization.inc"
}
static void write(const char* path,const void* ptr,size_t n) {
 std::ofstream f(path,std::ios::binary);f.write(static_cast<const char*>(ptr),n);if(!f)std::abort();
}
int main(int argc,char** argv) {
 if(argc!=3){std::fprintf(stderr,"usage: arm-export PROFILE.bin OUTPUT_PREFIX\n");return 2;}
 std::vector<unsigned char> bytes;
 if(!T8::Cache::Read(argv[1],bytes) || bytes.size()!=sizeof(Shader::Profile))return 3;
 Shader::Profile profile{};std::memcpy(&profile,bytes.data(),sizeof(profile));
 const std::string prefix=argv[2];write((prefix+".profile").c_str(),&profile,sizeof(profile));
 write((prefix+".abi").c_str(),t235_layout,sizeof(t235_layout));
 // Synthetic fixture: nested pointers, pointer tag removal, parent restoration, unmapped read.
 std::vector<u32> arena(128);T8::guest_base=reinterpret_cast<unsigned char*>(arena.data());
 T8::guest_size=arena.size()*4;T8::mapped={{0,T8::guest_size}};
 const u64 child=128;std::memcpy(arena.data()+16,&child,8);
 arena[18]=0x11223344;arena[19]=0x55667788;arena[33]=0xaabbccdd;
 u32 ud[16]{};u64 root=64 | 0x1234000000000000ULL;std::memcpy(ud,&root,8);
 using O=Shader::SrtOp;
 Shader::PersistentSrtInfo original;original.flattened_bufsize_dw=20;
 original.program={u32(O::PushPtrUd),0,u32(O::CopyImm),2,16,
 u32(O::PushPtrImm),0,u32(O::CopyImm),1,17,u32(O::PopPtr),
 u32(O::CopyImm),3,18,u32(O::CopyImm),999,19,u32(O::PopPtr),u32(O::End)};
 Serialization::Archive out;original.Serialize(out);auto encoded=out.TakeOff();
 write((prefix+".srt").c_str(),encoded.data(),encoded.size());
 Serialization::Archive in{std::move(encoded)};Shader::PersistentSrtInfo loaded;
 if(!loaded.Deserialize(in) || !in.IsEoS() || loaded.walker_func || loaded.walker_func_size || loaded.program!=original.program)return 4;
 u32 dst[20]{};Shader::RefreshSrt(loaded,ud,dst);
 if(dst[16]!=0x11223344 || dst[17]!=0xaabbccdd || dst[18]!=0x55667788 || dst[19])return 5;
 std::printf("T235_ARM_FOUNDATION profile_bytes=%zu layout_bytes=%zu srt_words=%zu depth=%llu PASS synthetic=1 shader_translation=0 nvk_validated=0\n",sizeof(profile),sizeof(t235_layout),loaded.program.size(),(unsigned long long)Shader::srt_max_depth.load());
 return 0;
}
#endif
