// SPDX-License-Identifier: MIT
#include "t3018_profile.h"
#include <cassert>
#include <atomic>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <thread>
#include <semaphore>
#include <time.h>
#include <unistd.h>
#include <sys/syscall.h>
extern "C" void r0s_test_reader(unsigned);
uint64_t cpu(){timespec t{};assert(!clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t));return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
int main(int argc,char** argv){
 assert(argc==3);unsigned mode=atoi(argv[2]);r0p_configure(6);r0s_configure(0,3050);r0p_begin(argv[1]);
 std::binary_semaphore go(0),done(0);uint64_t truth=0,checksum=1;unsigned cp_tid=0;
 std::thread cp([&]{
  cp_tid=unsigned(syscall(SYS_gettid));
  for(unsigned f=0;f<3;++f){go.acquire();auto t=cpu();T3018::Enter(f+1);
   for(unsigned p=0;p<32;++p){T3018::Packet packet(0,0xc0002700);for(unsigned i=0;i<20000;++i)checksum=(checksum*1664525+1013904223)^i;r0p_count(1,1);}
   // Deliberately unattributed CPU plus blocking: the residual must not be assigned to packets.
   for(unsigned i=0;i<200000;++i)checksum=(checksum*1664525+1013904223)^i;
   std::this_thread::sleep_for(std::chrono::milliseconds(8));T3018::Leave();if(f)truth+=cpu()-t;done.release();
  }
  go.acquire(); // Keep CP alive while the presenter reads its final border.
 });
 for(unsigned f=0;f<3;++f){go.release();done.acquire();if(f==1)r0s_test_reader(mode);else r0s_test_reader(0);r0p_frame();r0s_test_reader(0);}
 r0p_end();go.release();cp.join();
 printf("{\"truth_cpu_ns\":%llu,\"checksum\":%llu,\"cp_handle\":%u,\"presenter_handle\":%u}\n",(unsigned long long)truth,(unsigned long long)checksum,cp_tid,unsigned(syscall(SYS_gettid)));
}
