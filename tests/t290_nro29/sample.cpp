#include "t196_buffer_diag.h"
#include "lift_session.h"
#include <cassert>
#include <chrono>
#include <thread>
extern "C" void t290_memory_sample(uint64_t);
int main(int n,char**v){assert(n==2);assert(lift_session_reserve(v[1],"00000000000000000000000000000290",1,2));t196_init();
for(int i=0;i<4;i++){auto now=std::chrono::steady_clock::now().time_since_epoch();t290_memory_sample(std::chrono::duration_cast<std::chrono::milliseconds>(now).count());t196_range(1,2,3,4,5,6,7,8,9,10,0,0,0);t196_lifetime("create",1,0,4096,0,0,0);t196_lifetime("retire",1,0,4096,0,0,0);t196_lifetime("destroy",1,0,4096,0,0,0);std::this_thread::sleep_for(std::chrono::seconds(1));}
lift_session_end();}
