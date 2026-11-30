// SPDX-License-Identifier: GPL-2.0-or-later
#include "terminal_gpu.h"
#include <cassert>
#include <cstring>
#include <vector>
#include <string>
#include <thread>
#include <mutex>
struct Record{std::string event,payload;};std::vector<Record> records;std::mutex mutex;bool drop_records=false;
extern "C" uint64_t lift_terminal_clock_ns(){return 123456;}
extern "C" void lift_terminal_record(const char* e,const void* p,size_t n){std::lock_guard lock(mutex);if(drop_records){errno=EIO;return;}records.push_back({e,std::string(static_cast<const char*>(p),n)});errno=EIO;}
int main(){
 // No diagnostic logger/descriptor is installed: terminal hooks are unconditional.
 errno=ENOSPC;TerminalGPU::Reservation(false,-2,67108864,1);assert(errno==ENOSPC);
 TerminalGPU::Reservation(true,-2,33554432,2);TerminalGPU::Vma(-2,99);TerminalGPU::Image(-2,77);TerminalGPU::Error("gpu.counter",-4);
 TerminalGPU::Error("timeout",2);TerminalGPU::Error("success",0);
 std::vector<std::thread> threads;for(int i=0;i<8;++i)threads.emplace_back([]{TerminalGPU::Error("gpu.concurrent",-4);});for(auto& t:threads)t.join();
 int first=0;for(const auto& r:records){first+=r.event=="gpu.first_error";assert(r.payload.find("ns=123456")!=std::string::npos);}
 assert(first==1 && TerminalGPU::first_result==-2 && TerminalGPU::first_ready);
 assert(TerminalGPU::reserve_failures==2 && TerminalGPU::vma_failures==1 && TerminalGPU::image_failures==1);
 assert(records[0].event=="gpu.first_error" && records[1].event=="gpu.reserve.admission" && records[2].event=="gpu.reserve.driver");
 TerminalGPU::Values values;values.valid=1;values.total_limit=3200*Recovery1403::MiB;values.host_limit=2300*Recovery1403::MiB;values.total=100;values.host=50;
 auto prior=records.size();drop_records=true;errno=ENOSPC;TerminalGPU::Reservation(false,-2,11,0);assert(errno==ENOSPC && records.size()==prior && TerminalGPU::reserve_failures==3);
 char full[2048];auto n=TerminalGPU::Format(full,sizeof full,values);assert(n==strlen(full));assert(strstr(full,"total=100 host_visible=50") && strstr(full,"truncated=0") && strstr(full,"first_ns=123456"));
 char small[32];n=TerminalGPU::Format(small,sizeof small,values);assert(n==31 && small[31]==0 && strstr(small,"truncated=1"));
 char one[1];assert(TerminalGPU::Format(one,1,values)==0 && one[0]==0);assert(TerminalGPU::Format(nullptr,0,values)==0);
 puts("PASS diag OFF, first-error once, every reservation origin, common clock, concurrent callers, errno preserved");
}
