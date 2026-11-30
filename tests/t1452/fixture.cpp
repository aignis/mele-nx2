#include "terminal_gpu.h"
extern "C" {
#include "lift_terminal_runtime.h"
void lift_terminal_fast_enter(uint64_t,uint64_t,uint64_t);
void lift_terminal_fast_leave(uint64_t);
}
#include <cassert>
#include <climits>
#include <cstdlib>
#include <string>
static TerminalGPU::Values values;
extern "C" size_t lift_terminal_gpu_snapshot(char* out,size_t cap) {
 return TerminalGPU::Format(out,cap,values);
}
int main(int argc,char** argv){
 assert(argc==4);bool max=std::atoi(argv[2]);unsigned mode=std::strtoul(argv[3],nullptr,10);
 const uint64_t n=max?UINT64_MAX:0;
 values={n,n,n,n,n,n,n,n,n,n,max?UINT_MAX:0,mode};
 TerminalGPU::reserve_failures=n;TerminalGPU::vma_failures=n;TerminalGPU::image_failures=n;
 TerminalGPU::first_result=INT_MIN;TerminalGPU::first_ns=n;
 static std::string origin(64,'Z');TerminalGPU::first_origin=origin.c_str();TerminalGPU::first_ready=max;
 char direct[LIFT_TERMINAL_GPU_CAPACITY];auto size=TerminalGPU::Format(direct,sizeof direct,values);
 assert(size<sizeof direct-1);assert(std::strstr(direct," truncated=0"));
 std::string id(64,'B');assert(lift_terminal_init(argv[1],id.c_str(),id.c_str()));
 uint64_t args[38]={};args[5]=UINT64_MAX;
 std::string hle(80,'H');lift_terminal_hle_enter(hle.c_str(),UINT64_MAX,args,nullptr,0);
 lift_terminal_heartbeat_once();
}
