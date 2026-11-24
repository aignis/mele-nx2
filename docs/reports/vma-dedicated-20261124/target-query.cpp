#include <vk_mem_alloc.h>
extern "C" int e2_vma_dedicated_contract_probe(VmaAllocator allocator,VmaAllocation allocation,VmaAllocationInfo2 *out) {
 vmaGetAllocationInfo2(allocator,allocation,out);
 return out->dedicatedMemory==VK_TRUE;
}
