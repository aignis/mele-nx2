// CPU allocation guard for the stats serializer only. Public VMA layout/API unchanged.
struct T8VmaStatsAllocation { void* raw; size_t charge; };
struct T8VmaStatsBudget { const VkAllocationCallbacks* upstream; size_t live = 0; };
#ifndef T8_VMA_STATS_LIVE_LIMIT
#define T8_VMA_STATS_LIVE_LIMIT (8u * 1024u * 1024u)
#endif
#ifndef T8_VMA_STATS_STRING_LIMIT
#define T8_VMA_STATS_STRING_LIMIT (4u * 1024u * 1024u - 2048u)
#endif
static void* VKAPI_PTR T8VmaStatsAllocate(void* user,size_t size,size_t alignment,VkSystemAllocationScope scope)
{
    auto& budget=*static_cast<T8VmaStatsBudget*>(user);
    if(alignment<alignof(T8VmaStatsAllocation))alignment=alignof(T8VmaStatsAllocation);
    if(size>T8_VMA_STATS_LIVE_LIMIT || alignment>T8_VMA_STATS_LIVE_LIMIT)throw std::bad_alloc();
    const size_t charge=size+alignment+sizeof(T8VmaStatsAllocation);
    if(charge>T8_VMA_STATS_LIVE_LIMIT || budget.live>T8_VMA_STATS_LIVE_LIMIT-charge)throw std::bad_alloc();
    void* raw=budget.upstream&&budget.upstream->pfnAllocation?
        budget.upstream->pfnAllocation(budget.upstream->pUserData,charge,alignment,scope):
        VMA_SYSTEM_ALIGNED_MALLOC(charge,alignment);
    if(!raw)throw std::bad_alloc();
    const uintptr_t aligned=(reinterpret_cast<uintptr_t>(raw)+sizeof(T8VmaStatsAllocation)+alignment-1)&~(alignment-1);
    auto* header=reinterpret_cast<T8VmaStatsAllocation*>(aligned)-1;
    header->raw=raw;header->charge=charge;budget.live+=charge;
    return reinterpret_cast<void*>(aligned);
}
static void VKAPI_PTR T8VmaStatsFree(void* user,void* pointer)
{
    if(!pointer)return;
    auto& budget=*static_cast<T8VmaStatsBudget*>(user);
    const auto header=*(static_cast<T8VmaStatsAllocation*>(pointer)-1);
    budget.live-=header.charge;
    if(budget.upstream&&budget.upstream->pfnFree)budget.upstream->pfnFree(budget.upstream->pUserData,header.raw);
    else VMA_SYSTEM_ALIGNED_FREE(header.raw);
}
