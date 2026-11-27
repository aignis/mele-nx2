#include "t577_progress.h"
#include <cassert>
#include <memory>
static unsigned creates,marks,polls;
int main(){auto w=std::make_unique<T577::Window>();
 auto create=+[](VkDevice,const VkEventCreateInfo*,const VkAllocationCallbacks*,VkEvent* e)->VkResult{++creates;*e=(VkEvent)(uintptr_t)creates;return VK_SUCCESS;};
 auto mark=+[](VkCommandBuffer,VkEvent,VkPipelineStageFlags){++marks;};
 auto poll=+[](VkDevice,VkEvent)->VkResult{++polls;return VK_EVENT_SET;};
 for(unsigned i=0;i<5000;++i){w->Mark({},1,2,3,mark);w->Poll(poll);}assert(!creates&&!marks&&!polls&&w->used==0);
 assert(T577::Request());assert(!T577::Request());unsigned expected=1;assert(T577::state.compare_exchange_strong(expected,2));assert(w->Init({},7,create));assert(!T577::Request());
 for(unsigned i=0;i<4096;++i)w->Mark({},8,2,3,mark);
 assert(marks==4096 && creates==4096 && w->used==4096 && w->saturated==1 && T577::state==3);assert(!T577::Request());
 w->Mark({},9,2,3,mark);assert(marks==4096);w->submitted=w->used;
 for(unsigned i=0;i<64;++i)w->Poll(poll);assert(w->latest==4096);assert(T577::rejected==3);
 T577::Freeze();w->Poll(poll);assert(polls==4096);puts("PASS inactive / one arm / repeated requests / saturation / confirmed progress / freeze");}
