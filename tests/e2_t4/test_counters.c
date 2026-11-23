#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "lift_ceiling.h"
#include "allocation_limit.h"
#include "lift_job_memory.h"
#define CHECK(x) do{if(!(x)){printf("FAIL %d %s\n",__LINE__,#x);return 1;}}while(0)
int main(void){CHECK(e2_t4_allocation_limit(0)==0 && e2_t4_allocation_limit(42)==42 && e2_t4_allocation_limit(1024)==1024 && e2_t4_allocation_limit(UINT32_MAX)==1024); char out[8192]; lift_ceiling_record(1000000000ULL);lift_ceiling_record(1010000000ULL);lift_ceiling_record(1030000000ULL);lift_ceiling_record(1060000000ULL);
 CHECK(lift_ceiling_format(out,sizeof out)>0);CHECK(strstr(out,"flips=4 intervals=3 window=3 mean_ms=20.000000 median_ms=20.000000 p95_ms=30.000000"));
 LiftMemorySample before,after;LiftJobFailure failure={0}; lift_memory_sample(&before);
 lift_memory_vk_attempt(1);lift_memory_vk_attempt(1);lift_memory_vk_attempt(0);lift_memory_vk_alloc(1,11,100,LIFT_VK_STAGING);lift_memory_vk_alloc(1,12,200,LIFT_VK_STAGING);lift_memory_vk_free(1,11);lift_memory_sample(&after);
 CHECK(after.vk_alloc_attempts==3 && after.vk_alloc_failures==1 && after.vk_free_calls==1 && after.vk_live_bytes==200 && after.vk_peak_live==300);
 CHECK(after.vk[LIFT_VK_STAGING].allocated==300 && after.vk[LIFT_VK_STAGING].freed==100 && after.vk[LIFT_VK_STAGING].peak_live==300 && after.vk[LIFT_VK_STAGING].alloc_calls==2 && after.vk[LIFT_VK_STAGING].free_calls==1);
 lift_job_memory_close(16,16,LIFT_JOB_OK,0,&before,&failure);CHECK(lift_job_memory_format(out,sizeof out)>0);CHECK(strstr(out,"staging=300/100/peak:300/allocs:2/frees:1"));
 lift_memory_vk_free(1,12);lift_memory_sample(&after);CHECK(after.vk[LIFT_VK_STAGING].freed==300 && after.vk[LIFT_VK_STAGING].peak_live==300 && after.vk[LIFT_VK_STAGING].free_calls==2);
 puts("E2_T4_COUNTERS_PASS");return 0;}
