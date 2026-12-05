#include "infoOld.h"
#include "infoNew.h"
#include "video_core/amdgpu/resource.h"
#include "shader_recompiler/resource.h"
#include "core/libraries/kernel/process.h"
#include <vector>
#include "common/logging/log.h"
#include <sched.h>
#include <unistd.h>
namespace Common::Log { std::unordered_map<std::string_view,std::shared_ptr<spdlog::logger>> ALL_LOGGERS; }
namespace Common { std::string GetCurrentThreadName(){return "bank";} }
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
static int neo;
namespace Libraries::Kernel { s32 PS4_SYSV_ABI sceKernelIsNeoMode(){return neo;} }
void assert_fail_impl(){std::abort();}
[[noreturn]] void unreachable_impl(){std::abort();}
template<class T> std::vector<uint64_t> observable(const T& a){
 std::vector<uint64_t> v={uint64_t(a.pixel_format),uint64_t(a.type),a.props.is_volume,a.props.is_tiled,a.props.is_pow2,a.props.is_block,a.props.is_depth,a.props.has_stencil,a.size.width,a.size.height,a.size.depth,a.resources.levels,a.resources.layers,a.num_bits,a.num_samples,a.pitch,uint64_t(a.tile_mode),uint64_t(a.array_mode),a.guest_address,a.guest_size,a.bank_swizzle,a.alt_tile,a.stencil_addr,a.stencil_size,a.meta_info.cmask_addr,a.meta_info.fmask_addr,a.meta_info.htile_addr,uint64_t(a.meta_info.htile_clear_mask)};
 for(unsigned i=0;i<a.resources.levels;i++){auto m=a.mips_layout[i];v.insert(v.end(),{m.size,m.pitch,m.height,m.offset});}return v;
}
struct Input{AmdGpu::Image image; Shader::ImageResource desc;};
volatile uint64_t sink;
template<class T> __attribute__((noinline)) double run(const std::vector<Input>& cases){
 auto start=std::chrono::steady_clock::now();uint64_t total=0; constexpr unsigned loops=100;
 for(unsigned j=0;j<loops;j++)for(auto& x:cases){T a(x.image,x.desc);asm volatile(""::"g"(&a):"memory");total+=a.guest_size;}
 sink=total;return double(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count())/(loops*cases.size());
}
int main(){cpu_set_t cpus;CPU_ZERO(&cpus);if(sched_getaffinity(0,sizeof(cpus),&cpus)==0){for(int c=0;c<CPU_SETSIZE;c++)if(CPU_ISSET(c,&cpus)){CPU_ZERO(&cpus);CPU_SET(c,&cpus);if(sched_setaffinity(0,sizeof(cpus),&cpus))return 3;printf("CPU %d\n",c);break;}}using namespace AmdGpu;std::vector<Input> cases;
 for(auto fmt:{DataFormat::Format8,DataFormat::Format8_8_8_8,DataFormat::Format32,DataFormat::FormatBc1,DataFormat::FormatBc3,DataFormat::FormatBc7})
 for(auto mode:{TileMode::DisplayLinearAligned,TileMode::Thin1DThin,TileMode::Thin2DThin})
 for(auto dim:{1u,3u,32u,127u,1024u,16384u})for(auto mip:{1u,4u,16u})for(auto type:{ImageType::Color2D,ImageType::Color2DArray,ImageType::Color3D,ImageType::Color2DMsaa})for(unsigned pow=0;pow<2;pow++)for(unsigned alt=0;alt<2;alt++){
 if(IsBlockCoded(fmt)&&(mode==TileMode::Thin2DThin||type==ImageType::Color2DMsaa))continue;
 if(type==ImageType::Color2DMsaa&&mip==16)continue;
 Input x{};x.image=Image::Null(false);x.image.data_format=uint64_t(fmt);x.image.num_format=uint64_t(fmt==DataFormat::Format32?NumberFormat::Float:NumberFormat::Unorm);x.image.tiling_index=uint64_t(mode);x.image.width=dim-1;x.image.height=dim-1;x.image.pitch=dim-1;x.image.depth=type==ImageType::Color3D?6:2;x.image.type=uint64_t(type);x.image.last_level=mip-1;x.image.pow2pad=pow;x.image.alt_tile_mode=alt;x.image.base_address=0x123450;x.desc.is_depth=fmt==DataFormat::Format32;
 cases.push_back(x);
 }
 for(neo=0;neo<2;neo++)for(size_t i=0;i<cases.size();i++){auto& x=cases[i];VideoCore::ImageInfoOld a(x.image,x.desc);VideoCore::ImageInfoNew b(x.image,x.desc);auto av=observable(a),bv=observable(b);if(av!=bv){for(size_t j=0;j<av.size();j++)if(av[j]!=bv[j]){printf("FAIL case=%zu neo=%d field=%zu old=%llu new=%llu\n",i,neo,j,(unsigned long long)av[j],(unsigned long long)bv[j]);return 2;}}}
 printf("PASS cases=%zu neo_modes=2 fields=28+4*active_mips\n",cases.size());neo=0;
 for(int w=0;w<2;w++){run<VideoCore::ImageInfoOld>(cases);run<VideoCore::ImageInfoNew>(cases);}
 for(int k=0;k<15;k++){double a,b;if(k%2){b=run<VideoCore::ImageInfoNew>(cases);a=run<VideoCore::ImageInfoOld>(cases);}else{a=run<VideoCore::ImageInfoOld>(cases);b=run<VideoCore::ImageInfoNew>(cases);}printf("PAIR %d %.6f %.6f\n",k,a,b);fflush(stdout);}
}

