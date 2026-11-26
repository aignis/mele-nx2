#define main t149_unused_main
#include "../t149_run_logs/fixture.c"
#undef main
#include <vk_mem_alloc.h>
extern void t175_scratch(int32_t result,uint32_t size);
void t175_observed(VkResult result,const VkBufferCreateInfo *b,const VmaAllocationCreateInfo *a){
 printf("MOCK result=%d size=%llu buffer_usage=%u buffer_flags=%u memory_usage=%u allocation_flags=%u required_flags=%u preferred_flags=%u requested_memory_type_bits=%u pool_present=%u\n",
 result,(unsigned long long)b->size,b->usage,b->flags,(unsigned)a->usage,a->flags,a->requiredFlags,a->preferredFlags,a->memoryTypeBits,a->pool!=NULL);fflush(stdout);
}
int main(int argc,char **argv){
 assert(argc==3);numbers[0]=0x11;numbers[1]=0x22;
 lift_log_open_sd("sdmc:/diagnostic175.log");assert(!lift_diag_enabled());
 puts(lift_session_directory());fflush(stdout);
 int result=atoi(argv[1]);uint32_t size=(uint32_t)strtoull(argv[2],NULL,10);
 if(result){ring_lock();flush_lock();lock(&profile_lock);lock(&sample_lock);}
 t175_scratch(result,size);return 0;
}
