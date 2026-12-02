#include "renderer_lab_impl.h"
#include <vulkan/vulkan.hpp>
#include "commands116.h"
#include "capture116.h"
#include <cassert>
#include <cstdio>
#include <chrono>
static uint64_t forwarded;
extern "C" void vkCmdCopyBuffer(VkCommandBuffer,VkBuffer,VkBuffer,uint32_t,const VkBufferCopy*){++forwarded;}
int main(){
 using namespace vk;Blackbox116::Create(1,1,4096);Blackbox116::Create(1,2,4096);
 std::array<DescriptorBufferInfo,8> infos{};for(auto& i:infos){i.buffer=Buffer(VkBuffer(1));i.range=512;}
 std::array<WriteDescriptorSet,1> writes{};writes[0].descriptorCount=infos.size();writes[0].pBufferInfo=infos.data();
 struct Push{uint32_t words[32];}push{};Blackbox116::Command cmd{CommandBuffer(VkCommandBuffer(1))};
 for(unsigned trial=0;trial<5;++trial)for(unsigned phase=0;phase<3;++phase){
  const unsigned options=phase==1?2:0;assert(renderer_lab_v1_request(options)==0);RendererLabBlackbox::ApplyAtIdleBoundary();
  auto dispatch_before=Blackbox116::dispatches.next.load(),commands_before=Blackbox116::commands.next.load(),calls_before=forwarded;
  const auto begin=std::chrono::steady_clock::now();
  for(unsigned i=0;i<10000;++i){Blackbox116::Capture(22,20,Pipeline(VkPipeline(8)),99,writes,push,false,1,2,3);cmd.copyBuffer(Buffer(VkBuffer(1)),Buffer(VkBuffer(2)),BufferCopy{0,0,512});Blackbox116::Life(2,1,1,0,512,22,20);Blackbox116::Observed(20,1);}
  const auto ns=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-begin).count();
  assert(forwarded-calls_before==10000);std::printf("%u %u %lld %llu %llu\n",trial,options,(long long)ns,(unsigned long long)(Blackbox116::dispatches.next.load()-dispatch_before),(unsigned long long)(Blackbox116::commands.next.load()-commands_before));
 }
}
