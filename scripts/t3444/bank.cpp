#include <vulkan/vulkan.hpp>
#define T3367_BLACKBOX_GUARD 1
#include "commands116.h"
#include <cassert>
#include <future>
#include <iostream>
std::atomic<int> state{0};
extern "C" int lift_diag_enabled(){return state.load();}
unsigned calls;VkCommandBuffer expected_cb;VkBuffer expected_buffer;
extern "C" VKAPI_ATTR void VKAPI_CALL vkCmdFillBuffer(VkCommandBuffer cb,VkBuffer b,VkDeviceSize o,VkDeviceSize s,uint32_t v){assert(cb==expected_cb&&b==expected_buffer&&o==16&&s==32&&v==0x1234);++calls;}
void setup(){using namespace Blackbox116;fd=::open("/tmp/t3444-binary",O_RDWR|O_CREAT|O_TRUNC,0600);status_fd=::open("/tmp/t3444-status",O_RDWR|O_CREAT|O_TRUNC,0600);Journal115::fatal_fd=::open("/tmp/t3444-fatal",O_RDWR|O_CREAT|O_TRUNC,0600);assert(fd>=0&&status_fd>=0&&Journal115::fatal_fd>=0);dump_state=DumpState::Idle;dump_owner=0;}
int main(int argc,char**argv){using namespace Blackbox116;assert(argc==2);std::string mode=argv[1];setup();assert(!Recording());
if(mode=="forward") {expected_cb=reinterpret_cast<VkCommandBuffer>(0x1000);expected_buffer=reinterpret_cast<VkBuffer>(0x2000);Command c{vk::CommandBuffer(expected_cb)};for(int i=0;i<3;i++){state=i==1;c.fillBuffer(vk::Buffer(expected_buffer),16,32,0x1234);assert(calls==unsigned(i+1));}assert(commands.next==1);std::cout<<"PASS forwarding OFF/ON/OFF exact arguments once; fake Vulkan dispatch\n";return 0;}
assert(dispatches.next==0&&events.next==0&&commands.next==0&&observations.next==0);
if(mode=="empty"){assert(Dump("empty")==DumpResult::Complete);assert(dump_state==DumpState::Complete);assert(VA1354::lost);assert(dump_offset>0);}
else if(mode=="error"){::close(fd);fd=-1;assert(Dump("error")==DumpResult::Error);assert(dump_state==DumpState::Error);assert(dump_errno==EBADF);}
else if(mode=="followers"||mode=="followers-error"){bool fail=mode=="followers-error";if(fail){::close(fd);fd=-1;}std::promise<void> entered,release;auto gate=release.get_future();auto owner=std::async(std::launch::async,[&]{return Dump("owner",[&]{entered.set_value();gate.wait();});});entered.get_future().wait();auto follower=std::async(std::launch::async,[&]{return Dump("follower");});while(dump_busy==0)std::this_thread::yield();assert(follower.wait_for(std::chrono::milliseconds(30))==std::future_status::timeout);release.set_value();assert(owner.get()==(fail?DumpResult::Error:DumpResult::Complete));assert(follower.get()==(fail?DumpResult::Error:DumpResult::Complete));}
else if(mode=="timeout"){dump_state=DumpState::Writing;dump_owner=1;auto begin=std::chrono::steady_clock::now();assert(Dump("timeout")==DumpResult::Timeout);assert(std::chrono::steady_clock::now()-begin>=FatalWait);assert(dump_state==DumpState::Writing);}
else if(mode=="reentrant"){assert(Dump("owner",[]{assert(Dump("nested")==DumpResult::Reentrant);})==DumpResult::Complete);}
else assert(false);
assert(!Recording());std::cout<<"PASS "<<mode<<" real header, OFF, process closure\n";
}
