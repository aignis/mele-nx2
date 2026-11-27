#include "t609_vulkan_trace.h"
#include "t577_progress.h"
#include <cassert>
#include <string>
#include <thread>
#include <cstdio>
#include <cstdlib>
#include <atomic>
static bool forbid_heap=false;
void* operator new(std::size_t n){assert(!forbid_heap);if(auto p=std::malloc(n))return p;throw std::bad_alloc();}
void operator delete(void* p) noexcept {std::free(p);}
void operator delete(void* p,std::size_t) noexcept {std::free(p);}
static unsigned vk_calls;
static void VKAPI_CALL mark(VkCommandBuffer,VkEvent,VkPipelineStageFlags){++vk_calls;}
int main(){
 using namespace T55;
 auto cmd=reinterpret_cast<VkCommandBuffer>(uintptr_t(0x1234));
 T609::SetContext(cmd,7,42,9);
 auto g=trace.Life(T609::Buffer,0x55,256,true);
 T609::Use(cmd,T609::Buffer,0x55,16,64,g);
 auto use=trace.total;
 trace.Complete(7,42,9);auto completed=trace.total;
 trace.Life(T609::Buffer,0x55,0,false);auto death=trace.total;
 trace.Life(T609::Buffer,0x55,512,true);
 T609::Link(T609::Buffer,0x55,3,0xabcdef);T609::Command("vkCmdBeginRendering",cmd,{});auto pass=trace.total;
 T609::Work("vkCmdDraw",cmd,{3,1,0,0});auto draw=trace.total; // use data rows follow
 T609::Command("vkCmdEndRendering",cmd,{});auto endpass=trace.total;
 auto& w=T577::windows[0];w.enabled=true;w.stream=1;
 auto scope=T609::EventScope(cmd);auto first=scope.words[2];auto target=scope.words[4];
 w.Mark(cmd,42,0xab,0,mark,&scope);w.initialized=true;
 T609::Work("vkCmdDispatch",cmd,{2,3,4});
 auto internal=T609::EventScope(cmd);assert(internal.words[7]==0);
 T609::GuestWork(cmd);auto guest=T609::EventScope(cmd);assert(guest.words[7]==1);
 w.Mark(cmd,42,0,0xcd,mark,&guest);
 // Noise wraps ONLY the noisy stream, never life/semantic/event storage.
 for(unsigned i=0;i<Capacity*8;++i)T609::BindPipeline(cmd,reinterpret_cast<VkPipeline>(uintptr_t(0x99)),1);
 VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmd;
 T609::Submit(reinterpret_cast<VkQueue>(uintptr_t(7)),1,&si,VK_SUCCESS,true);
 T609::Submit(reinterpret_cast<VkQueue>(uintptr_t(7)),1,&si,VK_SUCCESS,false);
 auto l=trace.lost.load();trace.lock.test_and_set();T609::Work("vkCmdDispatch",cmd,{1,1,1});assert(trace.lost.load()==l+1);trace.lock.clear();
 Row r{};assert(trace.lifetime[0].Read(r));assert(r.generation==1 && r.words[2]==0 && r.words[3] && r.words[4]==death && r.words[5]==use && r.words[6]==completed && r.completed==42);
 assert(trace.lifetime[1].Read(r) && r.generation==2 && r.words[2]==1);assert(trace.lifetime[1].ReadLinks(r) && r.words[3]==0xabcdef);
 assert(w.scopes[0].Read(1,r) && r.object==T609::ID(cmd) && r.queue==7 && r.tick==42 && r.domain==9 && r.words[2]==first && r.words[4]==target && r.words[5]==pass && r.words[6]==endpass);
 bool work=false,submit=false;for(unsigned i=1;i<=trace.semantic_end;++i){Row v{};assert(trace.semantic[(i-1)%SemanticCapacity][((i-1)/SemanticCapacity)%2].Read(i,v));if(v.name && std::string(v.name)=="vkCmdDraw"){work=true;assert(v.words[11]==target);}if(v.name && std::string(v.name)=="submit_command_buffer"){submit=true;assert(v.words[2]==first && v.words[5]==pass && v.words[6]==endpass);}}assert(work && submit && draw>target);
 T577::Freeze();auto calls=vk_calls;auto total=trace.total;unsigned lines=0;
 // Exact production dump path with a sink that cannot allocate; producer lock held.
 trace.lock.test_and_set();forbid_heap=true;
 trace.Dump([&](const char*,int){++lines;});w.Dump([&](const char*,int){++lines;});
 forbid_heap=false;trace.lock.clear();assert(lines>Capacity && vk_calls==calls);
 T609::Work("after_fatal",cmd,{});assert(trace.total==total);
 printf("PASS reconstruction life_generations=2 first=%llu target=%llu pass=%llu end=%llu completed=42 wraps=8 contention_visible=1 frozen_no_heap_no_vulkan=1 trace_bytes=%zu events_bytes=%zu lines=%u\n",(unsigned long long)first,(unsigned long long)target,(unsigned long long)pass,(unsigned long long)endpass,sizeof(trace),sizeof(T577::windows),lines);
 printf("CPU attempts=%llu lost=%llu cost_ns=%llu snapshot_writes=%llu semantic_total=%llu\n",(unsigned long long)trace.attempts.load(),(unsigned long long)trace.lost.load(),(unsigned long long)trace.cost_ns.load(),(unsigned long long)trace.snapshot_writes.load(),(unsigned long long)trace.semantic_end.load());
}
