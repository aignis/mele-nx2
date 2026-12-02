#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "import_map.h"
extern uint8_t *guest;
extern unsigned lift_fast_trace_left;
extern _Thread_local unsigned lift_fast_hle_calls;
extern unsigned long long lift_tier2_counts[7];
extern uint64_t test_enter_trampoline(uint8_t *,uint64_t,uint64_t,uint64_t,uint64_t);
static uint64_t entry(const char *name){for(size_t i=0;i<me1_import_map_count;i++)if(me1_import_map[i].resolved_name&&!strcmp(me1_import_map[i].resolved_name,name))return me1_import_map[i].guest_entry;return 0;}
#define CHECK(x) do { if(!(x)){fprintf(stderr,"VC_DISPATCH_FAIL line=%d\n",__LINE__);return 1;} } while(0)
int vc_dispatch_test(void){
 uint64_t ma=entry("malloc"),ca=entry("calloc"),re=entry("realloc");CHECK(ma&&ca&&re);
 lift_fast_trace_left=0;
 CHECK(test_enter_trampoline(guest,ma,8,0,0));
 uint64_t p=test_enter_trampoline(guest,ca,5,9,0);CHECK(p&&p!=UINT64_MAX);
 CHECK(!test_enter_trampoline(guest,ca,UINT64_MAX,2,0));
 { uint64_t bad=test_enter_trampoline(guest,re,0x1234,8,0); if(bad) fprintf(stderr,"VC_DISPATCH_BAD_RESULT %llx\n",(unsigned long long)bad); CHECK(!bad); }
 CHECK(!test_enter_trampoline(guest,re,p,UINT64_MAX,0));
 CHECK(test_enter_trampoline(guest,re,p,0,0)==p);
 CHECK(test_enter_trampoline(guest,ma,32,0,0));
 uint64_t q=test_enter_trampoline(guest,re,p,4096,0);CHECK(q&&q!=p&&q!=UINT64_MAX);
 CHECK(test_enter_trampoline(guest,re,q,16,0)==q);
 CHECK(test_enter_trampoline(guest,ca,0,4,0));
 int tier=getenv("ME1_FAST_TIER2")&&getenv("ME1_FAST_TIER2")[0]=='1';
 CHECK(tier?(lift_tier2_counts[2]>0&&lift_tier2_counts[3]>0):(lift_tier2_counts[2]==0&&lift_tier2_counts[3]==0));
 printf("VC_DISPATCH_PASS tier=%d fast_calls=%u realloc=%llu calloc=%llu\n",tier,lift_fast_hle_calls,lift_tier2_counts[2],lift_tier2_counts[3]);return 0;
}
