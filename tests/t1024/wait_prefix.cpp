#include "lift_instrumentation.h"

#include "lift_overlay.h"
#include "lift_wait_profile.h"
#include <cstdint>
#include <cassert>
#include <cstdio>
#define _Thread_local thread_local
#define __SWITCH__ 1
using u64=uint64_t;
struct Thread{unsigned handle=7;} self;
Thread* threadGetSelf(){return &self;}
unsigned g_main_os_handle=7;
constexpr unsigned InfoType_ThreadTickCount=0,TickCountInfo_Total=0;
uint64_t clock_ns=100;
uint64_t wait_now_ns(){return ++clock_ns;}
int svcGetInfo(uint64_t*out,unsigned,unsigned,unsigned){*out=clock_ns;return 0;}
#define R_SUCCEEDED(x) ((x)==0)
uint64_t armTicksToNs(uint64_t n){return n;}
