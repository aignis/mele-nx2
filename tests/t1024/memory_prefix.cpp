#include "lift_instrumentation.h"
#include "t31_metrics.h"
#include "t376_metrics.h"
#include "t400_metrics.h"
#include <cstring>
#include <cassert>
#include <cstdio>
#define __SWITCH__ 1
constexpr unsigned ProcessTotalMemory=6,ProcessUsedMemory=7,CurrentProcessHandle=0;
unsigned kernel_queries,vma_queries,records,inits;
int trace_fd=1;
uint32_t svcGetInfo(uint64_t*out,unsigned which,unsigned,uint64_t){++kernel_queries;*out=which==6?1000:500;return 0;}
const char*lift_session_directory(){return "session";}
void t196_init(){++inits;trace_fd=1;}
void record(const char*,const char*,bool=false){++records;}
namespace T198 {struct Snapshot{uint64_t live{},peak{},returned{},errors{};};Snapshot Capture(){return {};}}
namespace T32 {inline std::atomic<uint64_t> drains{},freed{},waits{},image_bytes{};}
std::atomic<uint64_t> t33_vma_cached{},effective_budget_bytes{},gc_evicted_bytes{},active{},pending{},destroyed{};
std::atomic<void*>vma_allocator_handle{(void*)1};
uint64_t query(void*){++vma_queries;return 42;}
std::atomic<uint64_t(*)(void*)>vma_block_bytes_fn{query};
std::atomic<unsigned long long> t419_eop_finishes{};
uint64_t request;
extern "C" void t8_diag_reset(){}
