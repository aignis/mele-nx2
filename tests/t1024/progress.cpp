#define T577_ENABLE 1
#include "t577_progress.h"
#include <cassert>
#include <string>
unsigned created,destroyed,marks,polls;
VkResult create(VkDevice,const VkEventCreateInfo*,const VkAllocationCallbacks*,VkEvent*out){*out=(VkEvent)(uintptr_t)(++created);return VK_SUCCESS;}
void destroy(VkDevice,VkEvent,const VkAllocationCallbacks*){++destroyed;}
void mark(VkCommandBuffer,VkEvent,VkPipelineStageFlags){++marks;}
VkResult poll(VkDevice,VkEvent){++polls;return VK_EVENT_SET;}
extern "C" void t8_diag_reset(){}
int main(){lift_instrumentation_set(1);assert(!T577::Request());assert(T577::state==0);lift_instrumentation_set(0);assert(T577::Request());auto*w=T577::Allocate();assert(w && w->Init(VK_NULL_HANDLE,1,create));w->Mark(VK_NULL_HANDLE,1,10,20,mark);w->submitted=w->used;assert(marks==1);lift_instrumentation_set(1);w->Poll(poll);w->Mark(VK_NULL_HANDLE,2,10,20,mark);assert(polls==0 && marks==1 && T577::state==5);lift_instrumentation_set(0);w->Poll(poll);assert(polls==0);std::string report;w->Dump([&](const char*s,int n){report.append(s,n);});assert(report.find("history_status=not_collected")!=std::string::npos);w->Destroy(destroy);assert(created==T577::Capacity && destroyed==created);puts("PASS T577 rejects light request, discards old generation without polling/marks, retains destruction of all pending events");}
