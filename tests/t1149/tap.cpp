#include "hooks.h"
#include <cassert>
#include <cstdio>
static unsigned sends,queries;
extern "C" const char* lift_session_build(){assert(false);return "unused";}
extern "C" const char* lift_session_run(){assert(false);return "unused";}
extern "C" int lift_session_fatal_write(const char*,unsigned long){assert(false);return 0;}
extern "C" uint32_t nvIoctl(uint32_t,uint32_t,void*){++queries;return 0;}
extern "C" uint32_t nvIoctl2(uint32_t,uint32_t,void*,const void*,size_t){++sends;return 0;}
extern "C" uint32_t __wrap_nvIoctl2(uint32_t,uint32_t,void*,const void*,size_t);
int main(){
 assert(__wrap_nvIoctl2(1,0xc018481b,nullptr,nullptr,0)==0&&sends==1);
 SlmHooks::Start();assert(!SlmHooks::Admit(SlmHooks::Limit));
 assert(__wrap_nvIoctl2(1,0xc018481b,nullptr,nullptr,0)!=0&&sends==1&&queries==0);
 SlmHooks::Stop(); // Sticky failure must survive Stop, including persistence/exit.
 assert(__wrap_nvIoctl2(1,0xc018481b,nullptr,nullptr,0)!=0&&sends==1);
 puts("PASS actual channel tap veto; no fake send or health query");
}
