// SPDX-License-Identifier: GPL-2.0-or-later
// Experimental f952 translator harness; captured guest addresses are identity-mapped.
#include <sys/mman.h>
#include <sys/types.h>
#include <fcntl.h>
#include <unistd.h>
#include <algorithm>
#include <array>
#include <cerrno>
#include <cstdint>
#include <cstring>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <string>
#include "video_core/amdgpu/regs.h"
#include "video_core/texture_cache/image_info.h"
#include "shader_recompiler/recompiler.h"
#include "shader_recompiler/info.h"
#include "shader_recompiler/profile.h"
#include "shader_recompiler/backend/spirv/emit_spirv.h"

static void map_ranges(const char* path) {
    int fd=open(path,O_RDONLY); if(fd<0) throw std::runtime_error("cannot open capture");
    uint32_t h[6]; if(pread(fd,h,sizeof h,0)!=sizeof h) throw std::runtime_error("header");
    if(h[0]!=1177634125 || h[1]!=1162690898 || h[2]!=1) throw std::runtime_error("capture format");
    uint64_t off=24+uint64_t(h[3])*32;
    for(unsigned i=0;i<h[4];++i) {
        uint64_t row[2];if(pread(fd,row,16,off)!=16) throw std::runtime_error("range header"); off+=16;
        uint64_t start=row[0],end=start+row[1];if(end<start) throw std::runtime_error("range overflow");
        uint64_t lo=std::max<uint64_t>(start&~4095ull,65536),hi=(end+4095)&~4095ull;
        if(lo<hi){void* got=mmap((void*)lo,hi-lo,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
            if(got==MAP_FAILED) { std::cerr<<"mmap "<<std::hex<<lo<<" errno="<<errno<<"\n";throw std::runtime_error("guest range mapping"); }
            uint64_t from=std::max(start,lo);uint64_t remaining=end-from;uint64_t pos=off+(from-start);
            while(remaining){size_t chunk=std::min<uint64_t>(remaining,8u<<20);ssize_t n=pread(fd,(void*)from,chunk,pos);if(n<=0)throw std::runtime_error("capture short read");from+=n;pos+=n;remaining-=n;}
        } off+=row[1];
    } close(fd);
}
int main(int argc,char**argv) try {
 if(argc!=6) throw std::runtime_error("usage: exporter CAPTURE REGISTERS OUTPUT.spv DETAILS.txt PUSH.bin");
 AmdGpu::Regs regs{};std::ifstream in(argv[2],std::ios::binary);if(!in.read((char*)regs.reg_array.data(),regs.reg_array.size()*4))throw std::runtime_error("register snapshot");
 map_ranges(argv[1]);
 const auto& cs=regs.cs_program;
 auto params=AmdGpu::GetParams(cs);
 Shader::RuntimeInfo rt{};rt.Initialize(Shader::Stage::Compute);rt.num_user_data=cs.settings.num_user_regs;rt.num_allocated_vgprs=cs.settings.num_vgprs*4;
 rt.cs_info.workgroup_size={cs.num_thread_x.full,cs.num_thread_y.full,cs.num_thread_z.full};
 rt.cs_info.tgid_enable={cs.IsTgidEnabled(0),cs.IsTgidEnabled(1),cs.IsTgidEnabled(2)};rt.cs_info.shared_memory_size=cs.SharedMemSize();
 Shader::Profile prof{};prof.max_viewport_width=32768;prof.max_viewport_height=32768;prof.max_shared_memory_size=49152;prof.supported_spirv=0x10600;prof.subgroup_size=32;prof.support_int8=true;prof.support_int16=true;prof.support_int64=true;prof.support_float16=true;prof.support_float64=true;prof.supports_denorm_behavior_independence=true;prof.supports_rounding_mode_independence=true;prof.support_fp16_denorm_preserve=true;prof.support_fp32_round_to_zero=true;prof.support_fp64_round_to_zero=true;prof.support_fp16_signed_zero_inf_nan_preserve=true;prof.support_fp32_signed_zero_inf_nan_preserve=true;prof.support_fp64_signed_zero_inf_nan_preserve=true;prof.supports_buffer_int64_atomics=true;prof.supports_shared_int64_atomics=true;prof.supports_workgroup_explicit_memory_layout=true;prof.supports_fragment_shader_barycentric=true;prof.needs_manual_interpolation=true;prof.needs_lds_barriers=true;prof.needs_buffer_offsets=true;prof.needs_clip_distance_emulation=true;prof.supports_shader_stencil_export=false;
 Shader::Info info(Shader::Stage::Compute,Shader::LogicalStage::Compute,params);Shader::Pools pools;Shader::Backend::Bindings bind{};
 std::cerr<<"code="<<std::hex<<params.Base()<<std::dec<<" length="<<params.code.size()<<" workgroup="<<rt.cs_info.workgroup_size[0]<<","<<rt.cs_info.workgroup_size[1]<<","<<rt.cs_info.workgroup_size[2]<<" lds="<<rt.cs_info.shared_memory_size<<"\n";
 auto program=Shader::TranslateProgram(params.code,pools,info,rt,prof);auto spv=Shader::Backend::SPIRV::EmitSPIRV(prof,rt,program,bind);
 std::ofstream out(argv[3],std::ios::binary);out.write((char*)spv.data(),spv.size()*4);if(!out)throw std::runtime_error("write spv");
 Shader::PushData push{};
 push.xoffset=regs.viewport_control.xoffset_enable?regs.viewports[0].xoffset:0.f;
 push.yoffset=regs.viewport_control.yoffset_enable?regs.viewports[0].yoffset:0.f;
 push.xscale=regs.viewport_control.xscale_enable?regs.viewports[0].xscale:1.f;
 push.yscale=regs.viewport_control.yscale_enable?regs.viewports[0].yscale:1.f;
 Shader::Backend::Bindings pb{}; info.PushUd(pb,push);
 std::ofstream details(argv[4]);
 details<<"runtime\t"<<params.Base()<<"\t"<<params.code.size()*4<<"\t"<<rt.num_user_data<<"\t"<<rt.num_allocated_vgprs<<"\t"<<rt.cs_info.workgroup_size[0]<<"\t"<<rt.cs_info.workgroup_size[1]<<"\t"<<rt.cs_info.workgroup_size[2]<<"\t"<<rt.cs_info.shared_memory_size<<"\t"<<info.ud_mask.mask<<"\t"<<info.flattened_ud_buf.size()<<"\n";
 for(size_t i=0;i<info.buffers.size();i++){
   const auto& d=info.buffers[i];auto b=d.GetSharp(info);uint64_t addr=(uint64_t)b.base_address;uint64_t size=d.buffer_type==Shader::BufferType::Flatbuf?info.flattened_ud_buf.size()*4:b.GetSize();
   unsigned adjust=(!d.IsSpecial() && addr && size)?unsigned(addr%16):0;push.AddOffset(i,adjust);
   details<<"buffer\t"<<i<<"\t"<<unsigned(d.buffer_type)<<"\t"<<addr<<"\t"<<size<<"\t"<<d.is_written<<"\t"<<d.is_formatted<<"\t"<<d.sharp_idx<<"\t"<<adjust<<"\n";
 }
 for(size_t i=0;i<info.images.size();i++){
   const auto& d=info.images[i];auto image=d.GetSharp(info);VideoCore::ImageInfo ii(image,d);
   details<<"image\t"<<i<<"\t"<<image.Address()<<"\t"<<ii.guest_size<<"\t"<<d.is_written<<"\t"<<d.sharp_idx<<"\t"<<unsigned(image.data_format)<<"\t"<<unsigned(image.num_format)<<"\t"<<unsigned(image.type)<<"\t"<<ii.size.width<<"\t"<<ii.size.height<<"\t"<<ii.size.depth<<"\t"<<ii.pitch<<"\t"<<unsigned(ii.pixel_format)<<"\t"<<vk::to_string(ii.pixel_format)<<"\t"<<unsigned(image.tiling_index)<<"\t"<<d.NumBindings(info)<<"\n";
 }
 for(size_t i=0;i<info.samplers.size();i++){
   const auto& d=info.samplers[i];auto sampler=d.GetSharp(info);unsigned char raw[sizeof sampler];std::memcpy(raw,&sampler,sizeof raw);
   details<<"sampler\t"<<i<<"\t"<<d.sharp_idx<<"\t"<<d.associated_image<<"\t"<<d.is_inline_sampler<<"\t";
   static const char* hex="0123456789abcdef";for(auto b:raw)details<<hex[b>>4]<<hex[b&15];details<<"\n";
 }
 if(!details)throw std::runtime_error("details output");
 std::ofstream po(argv[5],std::ios::binary);po.write((char*)&push,sizeof push);if(!po)throw std::runtime_error("push output");
 std::cerr<<"spv_words="<<spv.size()<<" buffers="<<info.buffers.size()<<" images="<<info.images.size()<<" samplers="<<info.samplers.size()<<" push_bytes="<<sizeof push<<"\n";return 0;
} catch(const std::exception&e){std::cerr<<"ERROR: "<<e.what()<<"\n";return 1;}
