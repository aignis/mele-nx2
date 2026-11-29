
int main(){VkMemoryAllocateInfo info{VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO};info.allocationSize=16;VkDeviceMemory m;
 lift_instrumentation_set(1);flip=1;assert(allocate_trace(VK_NULL_HANDLE,&info,nullptr,&m)==VK_SUCCESS && allocation_stats==0 && T514::committed==16);
 flip=0;assert(allocate_trace(VK_NULL_HANDLE,&info,nullptr,&m)==VK_SUCCESS && allocation_stats==1 && T514::committed==32);
 flip=2;assert(allocate_trace(VK_NULL_HANDLE,&info,nullptr,&m)==VK_SUCCESS && allocation_stats==1 && T514::committed==48);
 flip=0;fail=true;assert(allocate_trace(VK_NULL_HANDLE,&info,nullptr,&m)!=VK_SUCCESS && allocation_errors==1 && T514::committed==48);
 auto n=allocation_stats;lift_instrumentation_set(1);assert(allocate_trace(VK_NULL_HANDLE,&info,nullptr,&m)!=VK_SUCCESS && allocation_errors==2 && allocation_stats==n && T514::committed==48);
 puts("PASS actual allocation wrapper: crossed/light timing discarded, T514 reserve/release and errors retained");}
