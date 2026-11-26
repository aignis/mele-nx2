#include <vk_mem_alloc.h>
#include "t276_memory_scope.h"
namespace {uint64_t Budget(VmaAllocator a){VmaBudget b[VK_MAX_MEMORY_HEAPS]{};const VkPhysicalDeviceMemoryProperties*p;vmaGetMemoryProperties(a,&p);vmaGetHeapBudgets(a,b);uint64_t n=0;for(unsigned i=0;i<p->memoryHeapCount;i++)n+=b[i].budget;return n;}
void Complete(T276::Scope&s,VmaAllocator a,VkResult r,VmaAllocation* allocation){VmaAllocationInfo info{};if(r==VK_SUCCESS&&allocation&&*allocation){vmaGetAllocationInfo(a,*allocation,&info);s.End(r,info.size,1,info.memoryType);}else s.End(r);}}
extern "C" VkResult __real_vmaCreateBuffer(VmaAllocator,const VkBufferCreateInfo*,const VmaAllocationCreateInfo*,VkBuffer*,VmaAllocation*,VmaAllocationInfo*);
extern "C" VkResult __real_vmaCreateImage(VmaAllocator,const VkImageCreateInfo*,const VmaAllocationCreateInfo*,VkImage*,VmaAllocation*,VmaAllocationInfo*);
extern "C" VkResult __wrap_vmaCreateBuffer(VmaAllocator a,const VkBufferCreateInfo*c,const VmaAllocationCreateInfo*f,VkBuffer*b,VmaAllocation*m,VmaAllocationInfo*i){
 T276::Scope s(T276::origin?T276::origin:"VMA.buffer",c->size,1,-1,Budget(a),1,"VMA_estimate_all_heaps");
 if(s.attempt.id)lift_memory_note("vma_buffer_flags",f->flags,f->memoryTypeBits,f->usage,0,c->usage,(uintptr_t)__builtin_return_address(0));
 auto r=__real_vmaCreateBuffer(a,c,f,b,m,i);Complete(s,a,r,m);return r;
}
extern "C" VkResult __wrap_vmaCreateImage(VmaAllocator a,const VkImageCreateInfo*c,const VmaAllocationCreateInfo*f,VkImage*b,VmaAllocation*m,VmaAllocationInfo*i){
 T276::Scope s(T276::origin?T276::origin:"VMA.image",0,0,-1,Budget(a),1,"VMA_estimate_all_heaps");
 if(s.attempt.id){lift_memory_note("image_dimensions_format_usage",c->extent.width,c->extent.height,c->extent.depth,c->format,c->usage,(uintptr_t)__builtin_return_address(0));lift_memory_note("image_layers_levels_flags",c->arrayLayers,c->mipLevels,f->flags,0,0,0);}
 auto r=__real_vmaCreateImage(a,c,f,b,m,i);Complete(s,a,r,m);return r;
}
