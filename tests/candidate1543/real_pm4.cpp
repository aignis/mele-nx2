#include <bits/stdc++.h>
#include "t8_guest_memory.h"
#define private public
#include "video_core/amdgpu/liverpool.h"
#undef private
#include "video_core/amdgpu/pm4_cmds.h"
#include "core/libraries/videoout/driver.h"
#include "common/logging/log.h"
#include "common/thread.h"
#include "graphics_stop1537.h"
#include "core/platform.h"
std::atomic<unsigned> yields1543{},starts1543{};
extern "C" void test_wait_yield1543(){++yields1543;}
namespace Libraries::Kernel {int sceKernelIsNeoMode(){return 0;}}
namespace VideoCore {void StartCapture(){++starts1543;}void EndCapture(){}}
namespace Common {void SetCurrentThreadName(const char*){} std::string GetCurrentThreadName(){return "test1543";}}
namespace Common::Log {std::unordered_map<std::string_view,std::shared_ptr<spdlog::logger>> ALL_LOGGERS;}
using namespace AmdGpu;
void wait_until(auto pred){auto end=std::chrono::steady_clock::now()+std::chrono::seconds(5);while(!pred()){assert(std::chrono::steady_clock::now()<end);std::this_thread::yield();}}
std::vector<uint32_t> wait_packet(){
 return {0xc0053c00u,0x13u,0x100u,0u,1u,~0u,0u};
}
int main(){
 std::atomic<unsigned> irq_events{};Platform::IrqC::Instance()->Register(Platform::InterruptId::GpuIdle,[&](auto){++irq_events;},&irq_events);
 std::vector<unsigned char> memory(0x1000);T8::guest_base=memory.data();T8::guest_size=memory.size();
 // The complete production TU is linked. Unexpected GPU/render operations trap.
 // Test-only observation at the original YIELD point proves the real predicate
 // was false before cancellation, with the guest word fixed at zero forever.
 for(unsigned scenario=0;scenario<6;++scenario){
 irq_events=0;yields1543=0;T8::guest_base=memory.data();T8::guest_size=memory.size();std::fill(memory.begin(),memory.end(),0);
 Liverpool gpu;gpu.ReserveCopyBufferSpace();Libraries::VideoOut::VideoOutPort port{};gpu.SetVoPort(&port);auto packet=wait_packet();std::vector<uint32_t> ccb;
 if(scenario==1)packet={0xc0010000u|(uint32_t(PM4ItOpcode::MemSemaphore)<<8),0x100u,(7u<<29)};
 if(scenario==2)ccb={0xc0000000u|(uint32_t(PM4ItOpcode::WaitOnDeCounterDiff)<<8),0u};
 if(scenario==3){std::memcpy(memory.data()+0x300,packet.data(),packet.size()*4);packet={0xc0020000u|(uint32_t(PM4ItOpcode::IndirectBuffer)<<8),0x300u,0u,7u};}
 if(scenario==5){T8::guest_base=reinterpret_cast<unsigned char*>(&port);T8::guest_size=sizeof(port);packet[2]=reinterpret_cast<unsigned char*>(&port.buffer_labels[0])-T8::guest_base;assert(port.IsVoLabel(reinterpret_cast<uint64_t*>(T8::guest_base+packet[2])));}
 uint32_t read_addr=0;
 if(scenario==4){auto id=gpu.asc_queues.insert();auto& q=gpu.asc_queues[id];q.read_addr=&read_addr;q.ring_size_dw=1024;q.tmp_dwords=0;q.pipe_id=0;gpu.SubmitAsc(1,packet);}else gpu.SubmitGfx(packet,ccb);
 Graphics1537::Gate gate;std::atomic<int> result=123;std::atomic<unsigned> guest_reentries{};
 std::atomic<bool> caller_entered{};auto ticket=gpu.SubmitDone();assert(ticket==1);
 std::thread caller([&]{Graphics1537::Lease lease(gate);assert(lease);caller_entered=true;if(gpu.WaitSubmitTicket(ticket)){++guest_reentries;result=0;}else result=-ECANCELED;});
 wait_until([&]{return yields1543.load()>0 && caller_entered.load();});assert(read_addr==0);if(scenario==5)assert(port.buffer_labels[0]==0);else assert(*reinterpret_cast<uint32_t*>(memory.data()+0x100)==0);
 assert(gate.Begin());gpu.SafeRequestCancel1543();caller.join();assert(result==-ECANCELED);assert(guest_reentries==0);assert(gate.Idle());
 gpu.SafeStopJoin1537();assert(!gpu.process_thread.joinable());assert(gpu.cp_stopped);assert(gpu.num_submits==0);assert(gpu.num_commands==0);assert(gpu.cp_submit_completed==0);assert(gpu.cp_submit_requested==ticket);assert(irq_events==0);
 assert(!gpu.WaitSubmitTicket(ticket));assert(gpu.SubmitDone()==0);assert(gpu.cp_submit_completed==0);
 bool rejected=false;try{gpu.SendCommand<true>([]{assert(false);});}catch(const Pm4Cancelled1543&){rejected=true;}assert(rejected);
 rejected=false;try{gpu.SubmitGfx(packet,{});}catch(const Pm4Cancelled1543&){rejected=true;}assert(rejected);
 }
 // Native callback with genuinely blocked body retains its synchronous caller
 // and admission. No semaphore release is fabricated on stop or timeout.
 {
 irq_events=0;Liverpool gpu;Graphics1537::Gate gate;std::mutex mutex;std::condition_variable cv;bool release=false;std::atomic<bool> entered=false,returned=false;
 std::thread caller([&]{Graphics1537::Lease lease(gate);assert(lease);gpu.SendCommand<true>([&]{std::unique_lock lock(mutex);entered=true;cv.wait(lock,[&]{return release;});});returned=true;});
 wait_until([&]{return entered.load();});gate.Begin();gpu.SafeRequestCancel1543();assert(!gate.Idle());assert(!returned.load());assert(gate.Poll(true)==Graphics1537::Partial);assert(!gate.CanDestroy());
 {std::lock_guard lock(mutex);release=true;}cv.notify_all();caller.join();gpu.SafeStopJoin1537();assert(returned.load());assert(gate.Idle());assert(gpu.cp_stopped);assert(gpu.cp_submit_completed==0);assert(irq_events==0);assert(gate.Poll()==Graphics1537::Partial);assert(!gate.CanDestroy());
 }
 // Genuine CPU parsing completion is retained, independently of cancellation;
 // it is not a GPU completion certificate.
 {
 Liverpool gpu;gpu.ReserveCopyBufferSpace();Libraries::VideoOut::VideoOutPort port{};gpu.SetVoPort(&port);auto packet=wait_packet();packet[4]=0;T8::guest_base=memory.data();T8::guest_size=memory.size();gpu.SubmitGfx(packet,{});auto ticket=gpu.SubmitDone();assert(gpu.WaitSubmitTicket(ticket));assert(irq_events>0);assert(gpu.cp_submit_completed==ticket);gpu.SafeRequestCancel1543();gpu.SafeStopJoin1537();assert(gpu.cp_submit_completed==ticket);
 }
 Platform::IrqC::Instance()->Unregister(Platform::InterruptId::GpuIdle,&irq_events);
 std::cout<<"PASS 8 actual full Liverpool TU scenarios (6 canceled guest waits, blocked callback timeout, genuine CPU ticket): frozen guest WaitRegMem, observed yield, stop, caller ECANCELED, joined worker, zero guest reentry, no completed ticket, post-stop admission rejected\n";
}
