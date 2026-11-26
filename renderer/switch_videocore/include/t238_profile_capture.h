// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include "t8_cache_io.h"
#include "shader_recompiler/profile.h"
#include "shader_recompiler/ir/passes/srt.h"
#include "lift_session.h"
#include <bit>
#include <sstream>
#include <cstddef>
namespace T238 {
inline bool Raw(const std::filesystem::path& path,const void* data,size_t size) {
 int fd=::open(path.string().c_str(),O_WRONLY|O_CREAT|O_EXCL,0600);
 if(fd<0)return false;
 const char* p=static_cast<const char*>(data);bool ok=true;size_t left=size;
 while(left){auto n=::write(fd,p,left);if(n<0 && errno==EINTR)continue;if(n<=0){ok=false;break;}p+=n;left-=n;}
 if(::fsync(fd))ok=false;if(::close(fd))ok=false;return ok;
}
inline bool Capture(const void* profile,size_t size) {
 const char* dir=lift_session_directory();const char* build=lift_session_build();const char* run=lift_session_run();
 if(!dir||!build||!run||size!=sizeof(Shader::Profile))return false;
 auto hash=XXH3_128bits(profile,size);char digest[33];
 std::snprintf(digest,sizeof digest,"%016llx%016llx",(unsigned long long)hash.high64,(unsigned long long)hash.low64);
 std::ostringstream m;
 m<<"schema\tME1_F952_PROFILE_CAPTURE_V1\n"<<"build\t"<<build<<"\nrun\t"<<run
  <<"\ncache_id\t"<<T8_CACHE_ID<<"\nprofile_hash_xxh3_128\t"<<digest
  <<"\nprofile_bytes\t"<<size<<"\ncompiler\t"<<__VERSION__
  <<"\narchitecture\t"
#ifdef __aarch64__
  <<"aarch64"
#else
  <<"x86_64"
#endif
  <<"\nendian\t"<<(std::endian::native==std::endian::little?"little":"big")
  <<"\nsizeof_size_t\t"<<sizeof(size_t)<<"\nsizeof_pointer\t"<<sizeof(void*)
  <<"\nalignof_Profile\t"<<alignof(Shader::Profile)
  <<"\nsizeof_PersistentSrtInfo\t"<<sizeof(Shader::PersistentSrtInfo)
  <<"\nalignof_PersistentSrtInfo\t"<<alignof(Shader::PersistentSrtInfo)
  <<"\nsrt_format\tportable-u32-program; serialized flattened_bufsize_dw then vector<u32>; no machine code\n";
#define T238_FIELD(T,F) m<<"field\t"#T "."#F"\t"<<offsetof(T,F)<<"\t"<<sizeof(((T*)nullptr)->F)<<"\n";
 T238_FIELD(Shader::Profile,max_viewport_width)
 T238_FIELD(Shader::Profile,max_viewport_height)
 T238_FIELD(Shader::Profile,max_shared_memory_size)
 T238_FIELD(Shader::Profile,supported_spirv)
 T238_FIELD(Shader::Profile,subgroup_size)
 T238_FIELD(Shader::Profile,support_int8)
 T238_FIELD(Shader::Profile,support_int16)
 T238_FIELD(Shader::Profile,support_int64)
 T238_FIELD(Shader::Profile,support_float16)
 T238_FIELD(Shader::Profile,support_float64)
 T238_FIELD(Shader::Profile,supports_denorm_behavior_independence)
 T238_FIELD(Shader::Profile,supports_rounding_mode_independence)
 T238_FIELD(Shader::Profile,support_fp16_denorm_preserve)
 T238_FIELD(Shader::Profile,support_fp16_denorm_flush)
 T238_FIELD(Shader::Profile,support_fp16_round_to_zero)
 T238_FIELD(Shader::Profile,support_fp32_denorm_preserve)
 T238_FIELD(Shader::Profile,support_fp32_denorm_flush)
 T238_FIELD(Shader::Profile,support_fp32_round_to_zero)
 T238_FIELD(Shader::Profile,support_fp64_denorm_preserve)
 T238_FIELD(Shader::Profile,support_fp64_denorm_flush)
 T238_FIELD(Shader::Profile,support_fp64_round_to_zero)
 T238_FIELD(Shader::Profile,support_fp16_signed_zero_inf_nan_preserve)
 T238_FIELD(Shader::Profile,support_fp32_signed_zero_inf_nan_preserve)
 T238_FIELD(Shader::Profile,support_fp64_signed_zero_inf_nan_preserve)
 T238_FIELD(Shader::Profile,supports_image_load_store_lod)
 T238_FIELD(Shader::Profile,supports_native_cube_calc)
 T238_FIELD(Shader::Profile,supports_trinary_minmax)
 T238_FIELD(Shader::Profile,supports_buffer_fp32_atomic_min_max)
 T238_FIELD(Shader::Profile,supports_image_fp32_atomic_min_max)
 T238_FIELD(Shader::Profile,supports_buffer_int64_atomics)
 T238_FIELD(Shader::Profile,supports_shared_int64_atomics)
 T238_FIELD(Shader::Profile,supports_workgroup_explicit_memory_layout)
 T238_FIELD(Shader::Profile,supports_amd_shader_explicit_vertex_parameter)
 T238_FIELD(Shader::Profile,supports_fragment_shader_barycentric)
 T238_FIELD(Shader::Profile,has_broken_spirv_clamp)
 T238_FIELD(Shader::Profile,lower_left_origin_mode)
 T238_FIELD(Shader::Profile,needs_manual_interpolation)
 T238_FIELD(Shader::Profile,needs_lds_barriers)
 T238_FIELD(Shader::Profile,needs_buffer_offsets)
 T238_FIELD(Shader::Profile,needs_unorm_fixup)
 T238_FIELD(Shader::Profile,needs_clip_distance_emulation)
 T238_FIELD(Shader::Profile,supports_shader_stencil_export)
 T238_FIELD(Shader::PersistentSrtInfo,program)
 T238_FIELD(Shader::PersistentSrtInfo,walker_func)
 T238_FIELD(Shader::PersistentSrtInfo,walker_func_size)
 T238_FIELD(Shader::PersistentSrtInfo,flattened_bufsize_dw)
#undef T238_FIELD
 m<<"srt_op\tEnd\t"<<unsigned(Shader::SrtOp::End)<<"\n"
  <<"srt_op\tPushPtrUd\t"<<unsigned(Shader::SrtOp::PushPtrUd)<<"\n"
  <<"srt_op\tPushPtrImm\t"<<unsigned(Shader::SrtOp::PushPtrImm)<<"\n"
  <<"srt_op\tCopyImm\t"<<unsigned(Shader::SrtOp::CopyImm)<<"\n"
  <<"srt_op\tPopPtr\t"<<unsigned(Shader::SrtOp::PopPtr)<<"\n";
 const std::filesystem::path root(dir);auto meta=m.str();
 bool ok=Raw(root/"f952-profile.raw",profile,size);
 if(ok)ok=T8::Cache::Write(root/"f952-profile.bin",profile,size);
 std::vector<unsigned char> check;
 if(ok)ok=T8::Cache::Read(root/"f952-profile.bin",check)&&check.size()==size&&!std::memcmp(check.data(),profile,size);
 if(ok)ok=Raw(root/"f952-profile.tsv",meta.data(),meta.size());
 std::fprintf(stderr,"T238_PROFILE build=%s run=%s ok=%d hash=%s bytes=%zu path=%s\n",build,run,ok,digest,size,dir);
 return ok;
}
}
