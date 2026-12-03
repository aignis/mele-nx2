#include <array>
#include <bit>
#include <cassert>
#include <cstdint>
#include <cstring>
#include <iostream>
#include <optional>
#include <span>
#include <tuple>
#include <vector>
#include <string>
#include <algorithm>
using u32=uint32_t;using u64=uint64_t;
#include "video_core/renderer_vulkan/buffer_binding_plan.h"
using Vulkan::BufferBindingOperation;
static std::vector<std::string> events;
static void record(std::string s,u64 a=0,u64 b=0,u64 c=0){events.push_back(s+":"+std::to_string(a)+":"+std::to_string(b)+":"+std::to_string(c));}
#define ASSERT assert
#define LOG_WARNING(...) record("warning")
constexpr u64 VK_NULL_HANDLE=0,VK_WHOLE_SIZE=~u64{};
namespace Common {u32 AlignDown(u32 a,u32 n){return a/n*n;}}
namespace Candidate115 {constexpr bool a=true;}
namespace AmdGpu {constexpr u32 NUM_CLIP_PLANES=2;struct Buffer {u64 base_address{},size{};u64 GetSize()const{return size;}};}
namespace VideoCore {using BufferId=u32;enum class MemoryUsage{Stream};}
namespace vk {enum class AccessFlagBits2{eShaderRead,eShaderWrite};enum class PipelineStageFlagBits2{eAllCommands};enum class DescriptorType{eStorageBuffer};}
namespace Shader {
struct Info;
struct BufferResource {BufferType buffer_type;bool is_written{},is_formatted{};u32 slot{};bool IsSpecial()const{return buffer_type!=BufferType::Guest;}AmdGpu::Buffer GetSharp(const Info&)const;};
struct Info {std::vector<BufferResource> buffers;std::vector<u32> flattened_ud_buf;u64 pgm_hash{};};
static std::array<AmdGpu::Buffer,128> sharps;
AmdGpu::Buffer BufferResource::GetSharp(const Info&)const {record("sharp",slot,sharps[slot].base_address,sharps[slot].size);return sharps[slot];}
namespace Backend {struct Bindings{u32 unified{},buffer{};};}
struct PushData {void AddOffset(u32 b,u32 a){record("push_offset",b,a);}};
}
struct Memory {u64 ClampRangeSize(u64 a,u64 n){record("clamp",a,n);return a==999?0:n;}};
struct Instance {u32 StorageMinAlignment(){return 16;}};
struct Buffer {u64 handle=1;std::array<char,4096> data{};u64 Handle()const{return handle;}u64 SizeBytes()const{return 128;}
 u64 Copy(const void* ptr,u32 size,u32){u64 hash=0;for(u32 i=0;i<size;++i)hash=hash*31+static_cast<const unsigned char*>(ptr)[i];record("copy",size,hash);return 16;}
 auto Map(u64 size,u32){record("map",size);data.fill(1);return std::pair{data.data(),u64(32)};}
 void Commit(){record("commit",std::count(data.begin(),data.end(),char(0)));}
 std::optional<u64> GetBarrier(vk::AccessFlagBits2 a,vk::PipelineStageFlagBits2){record("barrier",u32(a));return 99;}
};
struct Cache {Buffer buffer;u32 generation{};
 u32 FindBuffer(u64 addr,u64 size){record("find",addr,size);++generation;return addr==999?0:1;}
 auto ObtainBuffer(u64 addr,u64 size,bool write,bool fmt,u32 id){record("obtain",addr,size,(write?8:0)+(fmt?4:0)+id);buffer.handle=100+generation;return std::pair{&buffer,u32(addr%16)};}
 Buffer* GetGdsBuffer(){record("gds");return &buffer;}Buffer* GetBdaPageTableBuffer(){record("bda");return &buffer;}Buffer* GetFaultBuffer(){record("fault");return &buffer;}
 Buffer& GetUtilityBuffer(VideoCore::MemoryUsage){record("utility");return buffer;}
};
struct Texture {void InvalidateMemoryFromGPU(u64 a,u64 n){record("invalidate",a,n);}};
struct Liverpool {struct Plane{u32 data_x{},data_y{},data_z{},data_w{};};struct {struct{u32 user_clip_plane_enable{};}clipper_control;std::array<Plane,2> clip_user_data;}regs;
 struct Cs{u32 shared=8,groups=2;u32 SharedMemSize()const{return shared;}u32 NumWorkgroups()const{return groups;}}cs;const Cs& GetCsRegs(){return cs;}
};
struct BufferInfo{u64 handle,offset,size;BufferInfo(u64 h,u64 o,u64 s):handle(h),offset(o),size(s){}};
struct Write{u64 dstSet{};u32 dstBinding{},dstArrayElement{},descriptorCount{};vk::DescriptorType descriptorType{};BufferInfo* pBufferInfo{};};
struct Test {
 Memory memory_value;Memory* memory=&memory_value;Instance instance;Cache buffer_cache;Texture texture_cache;Liverpool lv;Liverpool* liverpool=&lv;
 std::vector<std::tuple<u32,AmdGpu::Buffer,u64>> buffer_bindings;std::vector<BufferInfo> buffer_infos;std::vector<u64> buffer_barriers;std::vector<Write> set_writes;u32 set_write_index{};
 void V1(const Shader::Info&,Shader::Backend::Bindings&,Shader::PushData&);
 void Plan(const Shader::Info&,std::span<const BufferBindingOperation>,Shader::Backend::Bindings&,Shader::PushData&);
};
// BODIES
int main(){
 size_t checks=0;
 for(int route=0;route<4;++route)for(int turn=0;turn<32;++turn){
  Shader::Info a,b;
  for(u32 i=0;i<35;++i){a.buffers.push_back({Shader::BufferType(i%7),bool(i%2),bool(i%3),i});b.buffers.push_back({Shader::BufferType((i+turn)%7),bool(i%3),bool(i%2),i+40});}
  a.flattened_ud_buf={u32(turn),2,3};b.flattened_ud_buf={5,u32(turn)};
  std::array<const Shader::Info*,3> stages{&a,nullptr,&b};Vulkan::BufferBindingPlan<Shader::Info> plan{stages};
  for(int update=0;update<4;++update){
   for(u32 i=0;i<128;++i)Shader::sharps[i]={update==0?0:((i%5==0)?999:u64(64+i%4*4+turn*16)),update==2?0:u64(32+i)};
   // Plan survives fresh UD/sharps and vector allocation changes in per-invocation state.
   a.flattened_ud_buf.push_back(u32(update));
   auto run=[&](bool cached){events.clear();Test t;t.buffer_cache.generation=route*1000;t.buffer_cache.buffer.handle=1+route;t.lv.regs.clipper_control.user_clip_plane_enable=update%2;t.lv.cs.shared=8+update;t.lv.cs.groups=1+turn%3;
    for(auto& p:t.lv.regs.clip_user_data)p={u32(turn),u32(update),3,4};
    // Descriptor pointers obey V1's capacity lifetime; grow storage before taking addresses.
    t.buffer_infos.reserve(128);Shader::Backend::Bindings binding{};Shader::PushData push;
    // Simulate all-stage texture fallback/merges BEFORE obtaining any buffer IDs.
    for(const auto* stage:stages){if(!stage)continue;record("textures",stage==&a?0:1,update+1);t.buffer_cache.generation+=update+1;}
    for(const auto* stage:stages){if(!stage)continue;binding.unified+=update+1;t.set_writes.resize(t.set_writes.size()+stage->buffers.size());
      if(cached)t.Plan(*stage,plan.Operations(*stage),binding,push);else t.V1(*stage,binding,push);
    }
    for(const auto& w:t.set_writes)record("descriptor",w.dstBinding,w.descriptorCount,w.pBufferInfo->handle);
    for(const auto& info:t.buffer_infos)record("bufferinfo",info.handle,info.offset,info.size);
    record("indices",binding.unified,binding.buffer);return events;
   };
   auto baseline=run(false),candidate=run(true);assert(baseline==candidate);++checks;
  }
 }
 std::cout<<"PASS actual V1/plan BindBuffers effects "<<checks<<" cases (4 command epochs; caller/texture operations modeled, no GPU execution)\n";
}
