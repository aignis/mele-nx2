// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "t55_cpu_trace.h"
#include <vulkan/vulkan.h>
#include <cstring>
#include <type_traits>
namespace T609 {
using namespace T55;
inline std::atomic<uint64_t> forwarded{};
enum Type:unsigned { Buffer=1,Image,View,Shader,Pipeline,Descriptor,CommandBuffer,Semaphore,BufferView,DeviceMemory };
template<class T> uint64_t ID(T h){if constexpr(std::is_pointer_v<T>)return reinterpret_cast<uint64_t>(h);else return static_cast<uint64_t>(h);}
inline auto& detail_lost=trace.detail_lost;inline auto& binding_lost=trace.binding_lost;inline auto& context_lost=trace.context_lost;
struct Binding {uint64_t set{},object{},generation{},offset{},size{};unsigned binding{},element{},type{};uint64_t command{};unsigned setIndex{},point{};};
inline std::array<Binding,4096> bindings{};
struct Context {uint64_t cmd{},queue{},tick{},domain{},last_command{},first_command{},last_work{},pass_begin{},pass_end{},guest_work{};std::array<uint64_t,2> pipelines{};std::array<std::array<uint64_t,8>,2> sets{};std::array<std::array<bool,8>,2> pushed{};};
inline std::array<Context,128> contexts{};
inline Context* ContextLocked(uint64_t cmd,bool create=false){for(auto& c:contexts)if(c.cmd==cmd)return &c;if(create)for(auto& c:contexts)if(!c.cmd){c.cmd=cmd;return &c;}return nullptr;}
inline void SetContext(VkCommandBuffer cmd,uint64_t queue,uint64_t tick,uint64_t domain=0){auto start=Now();if(!trace.Enter())return;auto* c=ContextLocked(ID(cmd),true);if(c){*c={ID(cmd),queue,tick,domain};c->first_command=trace.total+1;for(auto& b:bindings)if(b.command==ID(cmd))b={};}else ++context_lost;trace.Leave(start);}
inline Row BaseLocked(const char* name,VkCommandBuffer cmd){Row row{};row.kind=Kind::Command;row.name=name;row.object=ID(cmd);if(auto* c=ContextLocked(ID(cmd))){row.queue=c->queue;row.tick=c->tick;row.domain=c->domain;}else ++context_lost;return row;}
inline void Command(const char* name,VkCommandBuffer cmd,std::initializer_list<uint64_t> args){auto start=Now();if(!trace.Enter())return;auto row=BaseLocked(name,cmd);for(auto a:args){if(row.count==Words){++detail_lost;break;}row.words[row.count++]=a;}if(auto* c=ContextLocked(ID(cmd))){c->last_command=trace.total+1;if(std::strcmp(name,"vkCmdBeginRendering")==0){c->pass_begin=trace.total+1;c->pass_end=0;}if(std::strcmp(name,"vkCmdEndRendering")==0)c->pass_end=trace.total+1;}trace.Append(row);trace.Leave(start);}
inline void ResourceUseLocked(unsigned type,uint64_t object,uint64_t expected,uint64_t offset,uint64_t size,const Row& command){
 Row row{};row.kind=Kind::Use;row.name="binding_or_transfer";row.queue=command.queue;row.tick=command.tick;row.domain=command.domain;row.object=object;row.words={type,offset,size,command.ordinal,expected};row.count=5;
 auto* s=trace.Find(type,object,false);if(!s)row.fault=Unknown;else{row.generation=s->generation;row.user=s->user;row.completed=s->completed;row.words[5]=s->size;row.words[6]=(type==Buffer || type==Image)?s->shaders[6]:0;row.words[7]=(type==Buffer || type==Image)?s->shaders[7]:0;row.count=8;
 if(!s->live)row.fault|=Dead;if(expected && expected!=s->generation)row.fault|=Generation;
 // For images size is a subresource count; bytes are never inferred from extent.
 if((type==Buffer || type==DeviceMemory) && (offset>s->size || size>s->size-offset))row.fault|=Range;
 if(s->queue && (s->queue!=row.queue || s->domain!=row.domain) && s->user>s->completed){row.fault|=Pending;s->cross_domain_pending=true;++detail_lost;}if(s->cross_domain_pending)row.fault|=Pending;
 if(s->queue!=row.queue || s->domain!=row.domain){s->completed=0;}s->queue=row.queue;s->domain=row.domain;s->user=row.tick;row.user=s->user;row.completed=s->completed;}
 if(s){s->last_use=command.ordinal?command.ordinal:trace.total+1;trace.PublishResource(*s);}trace.Append(row);
 if(s){if((type==Buffer || type==Image) && s->shaders[6])ResourceUseLocked(DeviceMemory,s->shaders[6],s->shaders[7],s->shaders[5]+offset,type==Buffer?size:0,command);
 if(type==View)ResourceUseLocked(Image,s->shaders[0],s->shaders[1],0,0,command);
 if(type==BufferView)ResourceUseLocked(Buffer,s->shaders[0],s->shaders[1],s->shaders[2],s->shaders[3],command);}
}
inline void Use(VkCommandBuffer cmd,unsigned type,uint64_t object,uint64_t offset,uint64_t size,uint64_t generation=0){if(!object)return;auto start=Now();if(!trace.Enter())return;auto row=BaseLocked("use",cmd);if(auto* c=ContextLocked(ID(cmd)))row.ordinal=c->last_command;ResourceUseLocked(type,object,generation,offset,size,row);trace.Leave(start);}
inline void BindPipeline(VkCommandBuffer cmd,VkPipeline pipeline,unsigned point){auto start=Now();if(!trace.Enter())return;auto row=BaseLocked("vkCmdBindPipeline",cmd);row.words={ID(pipeline),point};row.count=2;auto* c=ContextLocked(ID(cmd));if(c)c->pipelines[point==VK_PIPELINE_BIND_POINT_COMPUTE]=ID(pipeline);trace.Append(row);trace.Leave(start);}
inline void BindSets(VkCommandBuffer cmd,unsigned first,unsigned count,const VkDescriptorSet* sets,unsigned dynamicCount,const uint32_t* offsets,unsigned point=0){auto start=Now();if(!trace.Enter())return;auto* c=ContextLocked(ID(cmd));
 for(unsigned i=0;i<count;++i){if(i>=8 || first+i>=8){++binding_lost;break;}if(c){c->sets[point==VK_PIPELINE_BIND_POINT_COMPUTE][first+i]=ID(sets[i]);c->pushed[point==VK_PIPELINE_BIND_POINT_COMPUTE][first+i]=false;}auto row=BaseLocked("vkCmdBindDescriptorSets",cmd);row.words={first+i,ID(sets[i]),dynamicCount};row.count=3;trace.Append(row);}
 for(unsigned i=0;i<dynamicCount && i<32;++i){auto row=BaseLocked("dynamic_offset",cmd);row.words={i,offsets[i]};row.count=2;trace.Append(row);}if(dynamicCount)binding_lost+=dynamicCount;
 trace.Leave(start);}
inline void DescriptorWrite(const VkWriteDescriptorSet& w,uint64_t command=0,unsigned setIndex=0,unsigned point=0){auto start=Now();if(!trace.Enter())return;
 for(unsigned i=0;i<w.descriptorCount && i<256;++i){Binding* b=nullptr;for(auto& x:bindings)if(x.point==point && x.command==command && x.set==ID(w.dstSet)&&x.binding==w.dstBinding&&x.element==w.dstArrayElement+i){b=&x;break;}if(!b)for(auto& x:bindings)if(!x.set && !x.command){b=&x;break;}if(!b){++binding_lost;break;}
 *b={ID(w.dstSet),0,0,0,0,w.dstBinding,w.dstArrayElement+i,0};b->command=command;b->setIndex=setIndex;b->point=point;if(command){auto* c=ContextLocked(command);if(c && setIndex<8)c->pushed[point][setIndex]=true;else ++binding_lost;}
 if((w.descriptorType==VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER || w.descriptorType==VK_DESCRIPTOR_TYPE_STORAGE_BUFFER || w.descriptorType==VK_DESCRIPTOR_TYPE_UNIFORM_BUFFER_DYNAMIC || w.descriptorType==VK_DESCRIPTOR_TYPE_STORAGE_BUFFER_DYNAMIC) && w.pBufferInfo){auto& v=w.pBufferInfo[i];b->type=Buffer;b->object=ID(v.buffer);b->offset=v.offset;b->size=v.range;}
 else if((w.descriptorType==VK_DESCRIPTOR_TYPE_SAMPLER || w.descriptorType==VK_DESCRIPTOR_TYPE_COMBINED_IMAGE_SAMPLER || w.descriptorType==VK_DESCRIPTOR_TYPE_SAMPLED_IMAGE || w.descriptorType==VK_DESCRIPTOR_TYPE_STORAGE_IMAGE || w.descriptorType==VK_DESCRIPTOR_TYPE_INPUT_ATTACHMENT) && w.pImageInfo){auto& v=w.pImageInfo[i];b->type=View;b->object=ID(v.imageView);}
 else if((w.descriptorType==VK_DESCRIPTOR_TYPE_UNIFORM_TEXEL_BUFFER || w.descriptorType==VK_DESCRIPTOR_TYPE_STORAGE_TEXEL_BUFFER) && w.pTexelBufferView){b->type=BufferView;b->object=ID(w.pTexelBufferView[i]);}else{++binding_lost;}
 if(auto* s=trace.Find(b->type,b->object,false)){b->generation=s->generation;if(b->size==VK_WHOLE_SIZE && b->offset<=s->size)b->size=s->size-b->offset;}
 Row row{};row.name="descriptor_write";row.object=b->set;row.words={b->binding,b->element,b->type,b->object,b->generation,b->offset,b->size};row.count=7;trace.Append(row);}
 if(w.descriptorCount>256)binding_lost+=w.descriptorCount-256;trace.Leave(start);}
inline void InvalidatePool(uint64_t pool){auto start=Now();if(!trace.Enter())return;for(auto& resource:trace.resources)if(resource.type==Descriptor && resource.live && resource.shaders[0]==pool){
 resource.live=false;Row row{};row.kind=Kind::Destroy;row.name="descriptor_pool_invalidate";row.object=resource.key;row.generation=resource.generation;row.user=resource.user;row.completed=resource.completed;row.fault=resource.user>resource.completed?Pending:None;trace.Append(row);resource.death=trace.total;trace.PublishResource(resource);
 for(auto& b:bindings)if(!b.command && b.set==resource.key)b={};}trace.Leave(start);}
inline void PushAddresses(VkCommandBuffer cmd,unsigned offset,unsigned size,const void* data){auto start=Now();if(!trace.Enter())return;auto row=BaseLocked("push_bda_candidate",cmd);
 for(unsigned i=0;i+8<=size && i<128;i+=8){uint64_t address;std::memcpy(&address,static_cast<const char*>(data)+i,8);if(!address)continue;
 for(auto& resource:trace.resources)if(resource.type==Buffer && resource.live && resource.shaders[4] && address>=resource.shaders[4] && address-resource.shaders[4]<resource.size){row.object=resource.key;row.generation=resource.generation;row.words={offset+i,address,address-resource.shaders[4],resource.size};row.count=4;trace.Append(row);break;}}
 trace.Leave(start);}
inline void CopyDescriptors(const VkCopyDescriptorSet& copy){auto start=Now();if(!trace.Enter())return;
 for(unsigned i=0;i<copy.descriptorCount && i<256;++i){Binding value{};bool found=false;for(const auto& b:bindings)if(!b.command && b.set==ID(copy.srcSet) && b.binding==copy.srcBinding && b.element==copy.srcArrayElement+i){value=b;found=true;break;}
 if(!found){++binding_lost;continue;}Binding* dst=nullptr;for(auto& b:bindings)if(!b.command && b.set==ID(copy.dstSet) && b.binding==copy.dstBinding && b.element==copy.dstArrayElement+i){dst=&b;break;}if(!dst)for(auto& b:bindings)if(!b.set && !b.command){dst=&b;break;}if(!dst){++binding_lost;break;}
 *dst=value;dst->set=ID(copy.dstSet);dst->binding=copy.dstBinding;dst->element=copy.dstArrayElement+i;
 Row row{};row.name="descriptor_copy";row.object=dst->set;row.words={ID(copy.srcSet),copy.srcBinding,copy.srcArrayElement+i,dst->binding,dst->element,dst->object,dst->generation,dst->offset,dst->size};row.count=9;trace.Append(row);}
 if(copy.descriptorCount>256)binding_lost+=copy.descriptorCount-256;trace.Leave(start);}
inline void Work(const char* name,VkCommandBuffer cmd,std::initializer_list<uint64_t> args){auto start=Now();if(!trace.Enter())return;auto row=BaseLocked(name,cmd);for(auto a:args)if(row.count<Words)row.words[row.count++]=a;
 auto* c=ContextLocked(ID(cmd));row.ordinal=trace.total+1;uint64_t ordinal=row.ordinal;unsigned point=std::strstr(name,"Dispatch")?1:0;if(c){c->last_command=ordinal;c->last_work=ordinal;c->guest_work=0;row.words[6]=c->pipelines[point];row.count=7;}trace.Append(row);row.ordinal=ordinal;
 if(c){ResourceUseLocked(Pipeline,c->pipelines[point],0,0,0,row);auto* p=trace.Find(Pipeline,c->pipelines[point],false);Row shaders=row;shaders.kind=Kind::PipelineShader;shaders.name="pipeline_shaders";shaders.object=c->pipelines[point];shaders.words={};shaders.count=8;if(p){for(unsigned i=0;i<8;++i)shaders.words[i]=p->shaders[i];shaders.generation=p->generation;}else shaders.fault=Unknown;trace.Append(shaders);
 for(const auto& b:bindings){unsigned setIndex=b.setIndex;bool matched=b.command==ID(cmd) && b.point==point && setIndex<8 && c->pushed[point][setIndex];if(!b.command){matched=false;for(unsigned j=0;j<8;++j)if(!c->pushed[point][j] && b.set && b.set==c->sets[point][j]){matched=true;setIndex=j;break;}}if(!matched)continue;
 Row bind=row;bind.name="work_binding";bind.words={ordinal,setIndex,b.set,b.binding,b.element,b.object,b.generation,b.offset,b.size,b.type,0};if(auto* ds=trace.Find(Descriptor,b.set,false))bind.words[10]=ds->generation;bind.count=11;trace.Append(bind);
 if(!b.command && b.set)ResourceUseLocked(Descriptor,b.set,0,0,0,row);if(b.object)ResourceUseLocked(b.type,b.object,b.generation,b.offset,b.size,row);

 }}trace.Leave(start);}
inline void Link(unsigned type,uint64_t object,unsigned index,uint64_t value){auto start=Now();if(!trace.Enter())return;if(auto* s=trace.Find(type,object,false))if(index<8){s->shaders[index]=value;trace.PublishResource(*s);}trace.Leave(start);}
inline uint64_t GenerationOf(unsigned type,uint64_t object){auto start=Now();if(!trace.Enter())return 0;auto* s=trace.Find(type,object,false);auto v=s?s->generation:0;trace.Leave(start);return v;}
inline void PipelineStage(VkPipeline pipeline,const VkPipelineShaderStageCreateInfo& stage){auto start=Now();if(!trace.Enter())return;auto* p=trace.Find(Pipeline,ID(pipeline),false);auto* s=trace.Find(Shader,ID(stage.module),false);Row row{};row.kind=Kind::PipelineShader;row.name="create_pipeline_shader";row.object=ID(pipeline);row.words={stage.stage,ID(stage.module),s?s->generation:0,s?s->shaders[0]:0};row.count=4;if(p){unsigned index=0;while(index<7 && p->shaders[index])++index;p->shaders[index]=s?s->shaders[0]:0;}else row.fault=Unknown;if(p)trace.PublishResource(*p);trace.Append(row);trace.Leave(start);}
inline void Submit(VkQueue queue,uint32_t count,const VkSubmitInfo* info,VkResult result,bool before){for(unsigned i=0;i<count && i<32;++i){const auto& v=info[i];const VkTimelineSemaphoreSubmitInfo* timeline=nullptr;
 for(auto* p=reinterpret_cast<const VkBaseInStructure*>(v.pNext);p;p=p->pNext)if(p->sType==VK_STRUCTURE_TYPE_TIMELINE_SEMAPHORE_SUBMIT_INFO)timeline=reinterpret_cast<const VkTimelineSemaphoreSubmitInfo*>(p);
 Row row{};row.name=before?"submit_begin":"submit_result";row.kind=Kind::Submit;row.queue=ID(queue);row.words={uint64_t(int64_t(result)),i,v.commandBufferCount};row.count=3;auto start=Now();if(trace.Enter()){if(v.commandBufferCount){if(auto* c=ContextLocked(ID(v.pCommandBuffers[0]))){row.tick=c->tick;row.domain=c->domain;}}else if(timeline && timeline->signalSemaphoreValueCount){row.tick=timeline->pSignalSemaphoreValues[0];row.domain=ID(v.pSignalSemaphores[0]);}trace.Append(row);trace.Leave(start);}
 if(!before)continue;
 for(unsigned j=0;j<v.commandBufferCount && j<128;++j){Row cmd=row;cmd.name="submit_command_buffer";cmd.object=ID(v.pCommandBuffers[j]);cmd.words={i,j};cmd.count=2;auto start=Now();if(trace.Enter()){if(auto* c=ContextLocked(cmd.object)){cmd.tick=c->tick;cmd.domain=c->domain;cmd.words={i,j,c->first_command,c->last_command,c->last_work,c->pass_begin,c->pass_end};cmd.count=7;}trace.Append(cmd);trace.Leave(start);}}
 for(unsigned j=0;j<v.waitSemaphoreCount && j<32;++j){Row dep=row;dep.name="submit_wait";dep.kind=Kind::Dependency;dep.object=ID(v.pWaitSemaphores[j]);dep.domain=dep.object;dep.tick=timeline && j<timeline->waitSemaphoreValueCount?timeline->pWaitSemaphoreValues[j]:0;dep.words={uint64_t(v.pWaitDstStageMask[j]),timeline?1u:0u};dep.count=2;trace.Record(dep);}
 for(unsigned j=0;j<v.signalSemaphoreCount && j<32;++j){auto tick=timeline && j<timeline->signalSemaphoreValueCount?timeline->pSignalSemaphoreValues[j]:0;Row dep=row;dep.name="submit_signal";dep.kind=Kind::Dependency;dep.object=ID(v.pSignalSemaphores[j]);dep.domain=dep.object;dep.tick=tick;trace.Record(dep);
 if(tick){auto start=Now();if(trace.Enter()){auto* s=trace.Find(Semaphore,dep.object,true);if(s){s->queue=ID(queue);s->user=tick;s->live=true;trace.PublishResource(*s);}trace.Leave(start);}}}
 if(v.commandBufferCount>128 || v.waitSemaphoreCount>32 || v.signalSemaphoreCount>32)++detail_lost;
 }if(count>32)detail_lost+=count-32;}
inline void Counter(VkSemaphore semaphore,uint64_t tick){uint64_t queue=0;auto start=Now();if(trace.Enter()){if(auto* s=trace.Find(Semaphore,ID(semaphore),false))queue=s->queue;trace.Leave(start);}if(queue)trace.Complete(queue,tick,ID(semaphore));}

// No GPU observation here. These ordinals describe CPU recording only.
inline void GuestWork(VkCommandBuffer cmd){auto start=Now();if(!trace.Enter())return;if(auto* c=ContextLocked(ID(cmd))){c->guest_work=c->last_work;auto r=BaseLocked("guest_dispatch",cmd);r.words={c->last_work};r.count=1;trace.Semantic(r);}trace.Leave(start);}
inline Row EventScope(VkCommandBuffer cmd){Row r{};r.kind=Kind::Marker;r.name="scope_unavailable";r.object=ID(cmd);auto start=Now();if(!trace.Enter()){r.fault=Unknown;return r;}r=BaseLocked("all_commands_preceding_marker_in_command_buffer",cmd);r.kind=Kind::Marker;if(auto* c=ContextLocked(ID(cmd))){r.words={0,0,c->first_command,trace.total,c->last_work,c->pass_begin,c->pass_end,c->guest_work==c->last_work?1u:0u};r.count=8;}else r.fault=Unknown;trace.Leave(start);return r;}
// Installed during device construction, before schedulers or allocator workers exist.
inline PFN_vkCreateBuffer real_vkCreateBuffer{};
inline VkResult VKAPI_CALL Hook_vkCreateBuffer(VkDevice device, const VkBufferCreateInfo* pCreateInfo, const VkAllocationCallbacks* pAllocator, VkBuffer* pBuffer){++forwarded;auto rc=real_vkCreateBuffer(device,pCreateInfo,pAllocator,pBuffer);if(rc==VK_SUCCESS)trace.Life(Buffer,ID(*pBuffer),pCreateInfo->size,true);return rc;}
inline PFN_vkDestroyBuffer real_vkDestroyBuffer{};
inline void VKAPI_CALL Hook_vkDestroyBuffer(VkDevice device, VkBuffer buffer, const VkAllocationCallbacks* pAllocator){++forwarded;trace.Life(Buffer,ID(buffer),0,false);real_vkDestroyBuffer(device,buffer,pAllocator);}
inline PFN_vkCreateImage real_vkCreateImage{};
inline VkResult VKAPI_CALL Hook_vkCreateImage(VkDevice device, const VkImageCreateInfo* pCreateInfo, const VkAllocationCallbacks* pAllocator, VkImage* pImage){++forwarded;auto rc=real_vkCreateImage(device,pCreateInfo,pAllocator,pImage);if(rc==VK_SUCCESS){trace.Life(Image,ID(*pImage),0,true);Link(Image,ID(*pImage),0,uint64_t(pCreateInfo->extent.width)|(uint64_t(pCreateInfo->extent.height)<<32));Link(Image,ID(*pImage),1,pCreateInfo->format);}return rc;}
inline PFN_vkDestroyImage real_vkDestroyImage{};
inline void VKAPI_CALL Hook_vkDestroyImage(VkDevice device, VkImage image, const VkAllocationCallbacks* pAllocator){++forwarded;trace.Life(Image,ID(image),0,false);real_vkDestroyImage(device,image,pAllocator);}
inline PFN_vkCreateImageView real_vkCreateImageView{};
inline VkResult VKAPI_CALL Hook_vkCreateImageView(VkDevice device, const VkImageViewCreateInfo* pCreateInfo, const VkAllocationCallbacks* pAllocator, VkImageView* pView){++forwarded;auto rc=real_vkCreateImageView(device,pCreateInfo,pAllocator,pView);if(rc==VK_SUCCESS){trace.Life(View,ID(*pView),0,true);Link(View,ID(*pView),0,ID(pCreateInfo->image));Link(View,ID(*pView),1,GenerationOf(Image,ID(pCreateInfo->image)));}return rc;}
inline PFN_vkDestroyImageView real_vkDestroyImageView{};
inline void VKAPI_CALL Hook_vkDestroyImageView(VkDevice device, VkImageView imageView, const VkAllocationCallbacks* pAllocator){++forwarded;trace.Life(View,ID(imageView),0,false);real_vkDestroyImageView(device,imageView,pAllocator);}
inline PFN_vkCreateShaderModule real_vkCreateShaderModule{};
inline VkResult VKAPI_CALL Hook_vkCreateShaderModule(VkDevice device, const VkShaderModuleCreateInfo* pCreateInfo, const VkAllocationCallbacks* pAllocator, VkShaderModule* pShaderModule){++forwarded;auto rc=real_vkCreateShaderModule(device,pCreateInfo,pAllocator,pShaderModule);if(rc==VK_SUCCESS){uint64_t hash=14695981039346656037ull;const auto* bytes=reinterpret_cast<const unsigned char*>(pCreateInfo->pCode);for(size_t i=0;i<pCreateInfo->codeSize;++i){hash^=bytes[i];hash*=1099511628211ull;}trace.Life(Shader,ID(*pShaderModule),pCreateInfo->codeSize,true);Link(Shader,ID(*pShaderModule),0,hash);}return rc;}
inline PFN_vkDestroyShaderModule real_vkDestroyShaderModule{};
inline void VKAPI_CALL Hook_vkDestroyShaderModule(VkDevice device, VkShaderModule shaderModule, const VkAllocationCallbacks* pAllocator){++forwarded;trace.Life(Shader,ID(shaderModule),0,false);real_vkDestroyShaderModule(device,shaderModule,pAllocator);}
inline PFN_vkCreateComputePipelines real_vkCreateComputePipelines{};
inline VkResult VKAPI_CALL Hook_vkCreateComputePipelines(VkDevice device, VkPipelineCache pipelineCache, uint32_t createInfoCount, const VkComputePipelineCreateInfo* pCreateInfos, const VkAllocationCallbacks* pAllocator, VkPipeline* pPipelines){++forwarded;auto rc=real_vkCreateComputePipelines(device,pipelineCache,createInfoCount,pCreateInfos,pAllocator,pPipelines);for(unsigned i=0;i<createInfoCount;++i)if(pPipelines[i]){trace.Life(Pipeline,ID(pPipelines[i]),0,true);PipelineStage(pPipelines[i],pCreateInfos[i].stage);}return rc;}
inline PFN_vkCreateGraphicsPipelines real_vkCreateGraphicsPipelines{};
inline VkResult VKAPI_CALL Hook_vkCreateGraphicsPipelines(VkDevice device, VkPipelineCache pipelineCache, uint32_t createInfoCount, const VkGraphicsPipelineCreateInfo* pCreateInfos, const VkAllocationCallbacks* pAllocator, VkPipeline* pPipelines){++forwarded;auto rc=real_vkCreateGraphicsPipelines(device,pipelineCache,createInfoCount,pCreateInfos,pAllocator,pPipelines);for(unsigned i=0;i<createInfoCount;++i)if(pPipelines[i]){trace.Life(Pipeline,ID(pPipelines[i]),0,true);for(unsigned j=0;j<pCreateInfos[i].stageCount;++j)PipelineStage(pPipelines[i],pCreateInfos[i].pStages[j]);}return rc;}
inline PFN_vkDestroyPipeline real_vkDestroyPipeline{};
inline void VKAPI_CALL Hook_vkDestroyPipeline(VkDevice device, VkPipeline pipeline, const VkAllocationCallbacks* pAllocator){++forwarded;trace.Life(Pipeline,ID(pipeline),0,false);real_vkDestroyPipeline(device,pipeline,pAllocator);}
inline PFN_vkUpdateDescriptorSets real_vkUpdateDescriptorSets{};
inline void VKAPI_CALL Hook_vkUpdateDescriptorSets(VkDevice device, uint32_t descriptorWriteCount, const VkWriteDescriptorSet* pDescriptorWrites, uint32_t descriptorCopyCount, const VkCopyDescriptorSet* pDescriptorCopies){++forwarded;for(unsigned i=0;i<descriptorWriteCount;++i)DescriptorWrite(pDescriptorWrites[i]);for(unsigned i=0;i<descriptorCopyCount;++i)CopyDescriptors(pDescriptorCopies[i]);real_vkUpdateDescriptorSets(device,descriptorWriteCount,pDescriptorWrites,descriptorCopyCount,pDescriptorCopies);}
inline PFN_vkCmdBindPipeline real_vkCmdBindPipeline{};
inline void VKAPI_CALL Hook_vkCmdBindPipeline(VkCommandBuffer commandBuffer, VkPipelineBindPoint pipelineBindPoint, VkPipeline pipeline){++forwarded;BindPipeline(commandBuffer,pipeline,pipelineBindPoint);real_vkCmdBindPipeline(commandBuffer,pipelineBindPoint,pipeline);}
inline PFN_vkCmdBindDescriptorSets real_vkCmdBindDescriptorSets{};
inline void VKAPI_CALL Hook_vkCmdBindDescriptorSets(VkCommandBuffer commandBuffer, VkPipelineBindPoint pipelineBindPoint, VkPipelineLayout layout, uint32_t firstSet, uint32_t descriptorSetCount, const VkDescriptorSet* pDescriptorSets, uint32_t dynamicOffsetCount, const uint32_t* pDynamicOffsets){++forwarded;BindSets(commandBuffer,firstSet,descriptorSetCount,pDescriptorSets,dynamicOffsetCount,pDynamicOffsets,pipelineBindPoint);real_vkCmdBindDescriptorSets(commandBuffer,pipelineBindPoint,layout,firstSet,descriptorSetCount,pDescriptorSets,dynamicOffsetCount,pDynamicOffsets);}
inline PFN_vkCmdPushConstants real_vkCmdPushConstants{};
inline void VKAPI_CALL Hook_vkCmdPushConstants(VkCommandBuffer commandBuffer, VkPipelineLayout layout, VkShaderStageFlags stageFlags, uint32_t offset, uint32_t size, const void* pValues){++forwarded;Command("vkCmdPushConstants",commandBuffer,{ID(layout),stageFlags,offset,size});for(unsigned i=0;i<size && i<128;i+=4){uint32_t value=0;std::memcpy(&value,static_cast<const char*>(pValues)+i,(size-i<4?size-i:4));Command("push_word",commandBuffer,{offset+i,value});}PushAddresses(commandBuffer,offset,size,pValues);if(size>128)detail_lost+=size-128;real_vkCmdPushConstants(commandBuffer,layout,stageFlags,offset,size,pValues);}
inline PFN_vkCmdDispatch real_vkCmdDispatch{};
inline void VKAPI_CALL Hook_vkCmdDispatch(VkCommandBuffer commandBuffer, uint32_t groupCountX, uint32_t groupCountY, uint32_t groupCountZ){++forwarded;Work("vkCmdDispatch",commandBuffer,{groupCountX,groupCountY,groupCountZ});real_vkCmdDispatch(commandBuffer,groupCountX,groupCountY,groupCountZ);}
inline PFN_vkCmdDispatchIndirect real_vkCmdDispatchIndirect{};
inline void VKAPI_CALL Hook_vkCmdDispatchIndirect(VkCommandBuffer commandBuffer, VkBuffer buffer, VkDeviceSize offset){++forwarded;Work("vkCmdDispatchIndirect",commandBuffer,{ID(buffer),offset});Use(commandBuffer,Buffer,ID(buffer),offset,12);real_vkCmdDispatchIndirect(commandBuffer,buffer,offset);}
inline PFN_vkCmdDraw real_vkCmdDraw{};
inline void VKAPI_CALL Hook_vkCmdDraw(VkCommandBuffer commandBuffer, uint32_t vertexCount, uint32_t instanceCount, uint32_t firstVertex, uint32_t firstInstance){++forwarded;Work("vkCmdDraw",commandBuffer,{vertexCount,instanceCount,firstVertex,firstInstance});real_vkCmdDraw(commandBuffer,vertexCount,instanceCount,firstVertex,firstInstance);}
inline PFN_vkCmdDrawIndexed real_vkCmdDrawIndexed{};
inline void VKAPI_CALL Hook_vkCmdDrawIndexed(VkCommandBuffer commandBuffer, uint32_t indexCount, uint32_t instanceCount, uint32_t firstIndex, int32_t vertexOffset, uint32_t firstInstance){++forwarded;Work("vkCmdDrawIndexed",commandBuffer,{indexCount,instanceCount,firstIndex,uint64_t(int64_t(vertexOffset)),firstInstance});real_vkCmdDrawIndexed(commandBuffer,indexCount,instanceCount,firstIndex,vertexOffset,firstInstance);}
inline PFN_vkCmdDrawIndirect real_vkCmdDrawIndirect{};
inline void VKAPI_CALL Hook_vkCmdDrawIndirect(VkCommandBuffer commandBuffer, VkBuffer buffer, VkDeviceSize offset, uint32_t drawCount, uint32_t stride){++forwarded;Work("vkCmdDrawIndirect",commandBuffer,{ID(buffer),offset,drawCount,stride});Use(commandBuffer,Buffer,ID(buffer),offset,drawCount?uint64_t(drawCount-1)*stride+16:0);real_vkCmdDrawIndirect(commandBuffer,buffer,offset,drawCount,stride);}
inline PFN_vkCmdDrawIndexedIndirect real_vkCmdDrawIndexedIndirect{};
inline void VKAPI_CALL Hook_vkCmdDrawIndexedIndirect(VkCommandBuffer commandBuffer, VkBuffer buffer, VkDeviceSize offset, uint32_t drawCount, uint32_t stride){++forwarded;Work("vkCmdDrawIndexedIndirect",commandBuffer,{ID(buffer),offset,drawCount,stride});Use(commandBuffer,Buffer,ID(buffer),offset,drawCount?uint64_t(drawCount-1)*stride+20:0);real_vkCmdDrawIndexedIndirect(commandBuffer,buffer,offset,drawCount,stride);}
inline PFN_vkCmdCopyBuffer real_vkCmdCopyBuffer{};
inline void VKAPI_CALL Hook_vkCmdCopyBuffer(VkCommandBuffer commandBuffer, VkBuffer srcBuffer, VkBuffer dstBuffer, uint32_t regionCount, const VkBufferCopy* pRegions){++forwarded;for(unsigned i=0;i<regionCount && i<64;++i){Command("vkCmdCopyBuffer",commandBuffer,{ID(srcBuffer),ID(dstBuffer),pRegions[i].srcOffset,pRegions[i].dstOffset,pRegions[i].size});Use(commandBuffer,Buffer,ID(srcBuffer),pRegions[i].srcOffset,pRegions[i].size);Use(commandBuffer,Buffer,ID(dstBuffer),pRegions[i].dstOffset,pRegions[i].size);}if(regionCount>64)detail_lost+=regionCount-64;real_vkCmdCopyBuffer(commandBuffer,srcBuffer,dstBuffer,regionCount,pRegions);}
inline PFN_vkCmdFillBuffer real_vkCmdFillBuffer{};
inline void VKAPI_CALL Hook_vkCmdFillBuffer(VkCommandBuffer commandBuffer, VkBuffer dstBuffer, VkDeviceSize dstOffset, VkDeviceSize size, uint32_t data){++forwarded;Command("vkCmdFillBuffer",commandBuffer,{ID(dstBuffer),dstOffset,size,data});Use(commandBuffer,Buffer,ID(dstBuffer),dstOffset,size==VK_WHOLE_SIZE?0:size);real_vkCmdFillBuffer(commandBuffer,dstBuffer,dstOffset,size,data);}
inline PFN_vkCmdCopyBufferToImage real_vkCmdCopyBufferToImage{};
inline void VKAPI_CALL Hook_vkCmdCopyBufferToImage(VkCommandBuffer commandBuffer, VkBuffer srcBuffer, VkImage dstImage, VkImageLayout dstImageLayout, uint32_t regionCount, const VkBufferImageCopy* pRegions){++forwarded;for(unsigned i=0;i<regionCount && i<64;++i){auto& v=pRegions[i];Command("vkCmdCopyBufferToImage",commandBuffer,{ID(srcBuffer),ID(dstImage),v.bufferOffset,v.bufferRowLength,v.bufferImageHeight,v.imageSubresource.aspectMask,v.imageSubresource.mipLevel,v.imageSubresource.baseArrayLayer,v.imageSubresource.layerCount,v.imageExtent.width,v.imageExtent.height,v.imageExtent.depth});Use(commandBuffer,Buffer,ID(srcBuffer),v.bufferOffset,0);Use(commandBuffer,Image,ID(dstImage),0,0);}if(regionCount>64)detail_lost+=regionCount-64;real_vkCmdCopyBufferToImage(commandBuffer,srcBuffer,dstImage,dstImageLayout,regionCount,pRegions);}
inline PFN_vkCmdCopyImageToBuffer real_vkCmdCopyImageToBuffer{};
inline void VKAPI_CALL Hook_vkCmdCopyImageToBuffer(VkCommandBuffer commandBuffer, VkImage srcImage, VkImageLayout srcImageLayout, VkBuffer dstBuffer, uint32_t regionCount, const VkBufferImageCopy* pRegions){++forwarded;for(unsigned i=0;i<regionCount && i<64;++i){auto& v=pRegions[i];Command("vkCmdCopyImageToBuffer",commandBuffer,{ID(dstBuffer),ID(srcImage),v.bufferOffset,v.bufferRowLength,v.bufferImageHeight,v.imageSubresource.aspectMask,v.imageSubresource.mipLevel,v.imageSubresource.baseArrayLayer,v.imageSubresource.layerCount,v.imageExtent.width,v.imageExtent.height,v.imageExtent.depth});Use(commandBuffer,Buffer,ID(dstBuffer),v.bufferOffset,0);Use(commandBuffer,Image,ID(srcImage),0,0);}if(regionCount>64)detail_lost+=regionCount-64;real_vkCmdCopyImageToBuffer(commandBuffer,srcImage,srcImageLayout,dstBuffer,regionCount,pRegions);}
inline PFN_vkCmdCopyImage real_vkCmdCopyImage{};
inline void VKAPI_CALL Hook_vkCmdCopyImage(VkCommandBuffer commandBuffer, VkImage srcImage, VkImageLayout srcImageLayout, VkImage dstImage, VkImageLayout dstImageLayout, uint32_t regionCount, const VkImageCopy* pRegions){++forwarded;Command("vkCmdCopyImage",commandBuffer,{ID(srcImage),ID(dstImage),srcImageLayout,dstImageLayout,regionCount});for(unsigned i=0;i<regionCount && i<64;++i){auto& v=pRegions[i];Command("image_copy_extent",commandBuffer,{v.srcSubresource.aspectMask,v.srcSubresource.mipLevel,v.srcSubresource.baseArrayLayer,v.srcSubresource.layerCount,v.dstSubresource.aspectMask,v.dstSubresource.mipLevel,v.dstSubresource.baseArrayLayer,v.dstSubresource.layerCount,v.extent.width,v.extent.height,v.extent.depth});}if(regionCount>64)detail_lost+=regionCount-64;Use(commandBuffer,Image,ID(srcImage),0,0);Use(commandBuffer,Image,ID(dstImage),0,0);real_vkCmdCopyImage(commandBuffer,srcImage,srcImageLayout,dstImage,dstImageLayout,regionCount,pRegions);}
inline PFN_vkCmdBlitImage real_vkCmdBlitImage{};
inline void VKAPI_CALL Hook_vkCmdBlitImage(VkCommandBuffer commandBuffer, VkImage srcImage, VkImageLayout srcImageLayout, VkImage dstImage, VkImageLayout dstImageLayout, uint32_t regionCount, const VkImageBlit* pRegions, VkFilter filter){++forwarded;Command("vkCmdBlitImage",commandBuffer,{ID(srcImage),ID(dstImage),srcImageLayout,dstImageLayout,regionCount});Use(commandBuffer,Image,ID(srcImage),0,0);Use(commandBuffer,Image,ID(dstImage),0,0);real_vkCmdBlitImage(commandBuffer,srcImage,srcImageLayout,dstImage,dstImageLayout,regionCount,pRegions,filter);}
inline PFN_vkCmdResolveImage real_vkCmdResolveImage{};
inline void VKAPI_CALL Hook_vkCmdResolveImage(VkCommandBuffer commandBuffer, VkImage srcImage, VkImageLayout srcImageLayout, VkImage dstImage, VkImageLayout dstImageLayout, uint32_t regionCount, const VkImageResolve* pRegions){++forwarded;Command("vkCmdResolveImage",commandBuffer,{ID(srcImage),ID(dstImage),srcImageLayout,dstImageLayout,regionCount});for(unsigned i=0;i<regionCount && i<64;++i){auto& v=pRegions[i];Command("image_copy_extent",commandBuffer,{v.srcSubresource.aspectMask,v.srcSubresource.mipLevel,v.srcSubresource.baseArrayLayer,v.srcSubresource.layerCount,v.dstSubresource.aspectMask,v.dstSubresource.mipLevel,v.dstSubresource.baseArrayLayer,v.dstSubresource.layerCount,v.extent.width,v.extent.height,v.extent.depth});}if(regionCount>64)detail_lost+=regionCount-64;Use(commandBuffer,Image,ID(srcImage),0,0);Use(commandBuffer,Image,ID(dstImage),0,0);real_vkCmdResolveImage(commandBuffer,srcImage,srcImageLayout,dstImage,dstImageLayout,regionCount,pRegions);}
inline PFN_vkCmdPipelineBarrier real_vkCmdPipelineBarrier{};
inline void VKAPI_CALL Hook_vkCmdPipelineBarrier(VkCommandBuffer commandBuffer, VkPipelineStageFlags srcStageMask, VkPipelineStageFlags dstStageMask, VkDependencyFlags dependencyFlags, uint32_t memoryBarrierCount, const VkMemoryBarrier* pMemoryBarriers, uint32_t bufferMemoryBarrierCount, const VkBufferMemoryBarrier* pBufferMemoryBarriers, uint32_t imageMemoryBarrierCount, const VkImageMemoryBarrier* pImageMemoryBarriers){++forwarded;Command("vkCmdPipelineBarrier",commandBuffer,{srcStageMask,dstStageMask,dependencyFlags,memoryBarrierCount,bufferMemoryBarrierCount,imageMemoryBarrierCount});for(unsigned i=0;i<memoryBarrierCount && i<64;++i)Command("memory_barrier",commandBuffer,{pMemoryBarriers[i].srcAccessMask,pMemoryBarriers[i].dstAccessMask});for(unsigned i=0;i<bufferMemoryBarrierCount && i<64;++i){auto& v=pBufferMemoryBarriers[i];Command("buffer_barrier",commandBuffer,{ID(v.buffer),v.offset,v.size,v.srcAccessMask,v.dstAccessMask,v.srcQueueFamilyIndex,v.dstQueueFamilyIndex});Use(commandBuffer,Buffer,ID(v.buffer),v.offset,v.size==VK_WHOLE_SIZE?0:v.size);}for(unsigned i=0;i<imageMemoryBarrierCount && i<64;++i){auto& v=pImageMemoryBarriers[i];Command("image_barrier",commandBuffer,{ID(v.image),v.srcAccessMask,v.dstAccessMask,v.oldLayout,v.newLayout,v.srcQueueFamilyIndex,v.dstQueueFamilyIndex,v.subresourceRange.aspectMask,v.subresourceRange.baseMipLevel,v.subresourceRange.levelCount,v.subresourceRange.baseArrayLayer,v.subresourceRange.layerCount});Use(commandBuffer,Image,ID(v.image),0,0);}if(memoryBarrierCount>64 || bufferMemoryBarrierCount>64 || imageMemoryBarrierCount>64)++detail_lost;real_vkCmdPipelineBarrier(commandBuffer,srcStageMask,dstStageMask,dependencyFlags,memoryBarrierCount,pMemoryBarriers,bufferMemoryBarrierCount,pBufferMemoryBarriers,imageMemoryBarrierCount,pImageMemoryBarriers);}
inline PFN_vkQueueSubmit real_vkQueueSubmit{};
inline VkResult VKAPI_CALL Hook_vkQueueSubmit(VkQueue queue, uint32_t submitCount, const VkSubmitInfo* pSubmits, VkFence fence){++forwarded;Submit(queue,submitCount,pSubmits,VK_NOT_READY,true);auto rc=real_vkQueueSubmit(queue,submitCount,pSubmits,fence);Submit(queue,submitCount,pSubmits,rc,false);return rc;}
inline PFN_vkGetSemaphoreCounterValue real_vkGetSemaphoreCounterValue{};
inline VkResult VKAPI_CALL Hook_vkGetSemaphoreCounterValue(VkDevice device, VkSemaphore semaphore, uint64_t* pValue){++forwarded;auto rc=real_vkGetSemaphoreCounterValue(device,semaphore,pValue);if(rc==VK_SUCCESS)Counter(semaphore,*pValue);return rc;}
inline PFN_vkAllocateDescriptorSets real_vkAllocateDescriptorSets{};
inline VkResult VKAPI_CALL Hook_vkAllocateDescriptorSets(VkDevice device, const VkDescriptorSetAllocateInfo* pAllocateInfo, VkDescriptorSet* pDescriptorSets){++forwarded;auto rc=real_vkAllocateDescriptorSets(device,pAllocateInfo,pDescriptorSets);if(rc==VK_SUCCESS)for(unsigned i=0;i<pAllocateInfo->descriptorSetCount;++i){trace.Life(Descriptor,ID(pDescriptorSets[i]),0,true);Link(Descriptor,ID(pDescriptorSets[i]),0,ID(pAllocateInfo->descriptorPool));auto start=Now();if(trace.Enter()){for(auto& b:bindings)if(b.set==ID(pDescriptorSets[i]))b={};trace.Leave(start);}}return rc;}
inline PFN_vkFreeDescriptorSets real_vkFreeDescriptorSets{};
inline VkResult VKAPI_CALL Hook_vkFreeDescriptorSets(VkDevice device, VkDescriptorPool descriptorPool, uint32_t descriptorSetCount, const VkDescriptorSet* pDescriptorSets){++forwarded;auto rc=real_vkFreeDescriptorSets(device,descriptorPool,descriptorSetCount,pDescriptorSets);if(rc==VK_SUCCESS)for(unsigned i=0;i<descriptorSetCount;++i)trace.Life(Descriptor,ID(pDescriptorSets[i]),0,false);return rc;}
inline PFN_vkCmdPushDescriptorSetKHR real_vkCmdPushDescriptorSetKHR{};
inline void VKAPI_CALL Hook_vkCmdPushDescriptorSetKHR(VkCommandBuffer commandBuffer, VkPipelineBindPoint pipelineBindPoint, VkPipelineLayout layout, uint32_t set, uint32_t descriptorWriteCount, const VkWriteDescriptorSet* pDescriptorWrites){++forwarded;for(unsigned i=0;i<descriptorWriteCount;++i)DescriptorWrite(pDescriptorWrites[i],ID(commandBuffer),set,pipelineBindPoint==VK_PIPELINE_BIND_POINT_COMPUTE);Command("vkCmdPushDescriptorSetKHR",commandBuffer,{pipelineBindPoint,ID(layout),set,descriptorWriteCount});real_vkCmdPushDescriptorSetKHR(commandBuffer,pipelineBindPoint,layout,set,descriptorWriteCount,pDescriptorWrites);}
inline PFN_vkCmdPipelineBarrier2 real_vkCmdPipelineBarrier2{};
inline void VKAPI_CALL Hook_vkCmdPipelineBarrier2(VkCommandBuffer                   commandBuffer, const VkDependencyInfo*                             pDependencyInfo){++forwarded;Command("vkCmdPipelineBarrier2",commandBuffer,{pDependencyInfo->dependencyFlags,pDependencyInfo->memoryBarrierCount,pDependencyInfo->bufferMemoryBarrierCount,pDependencyInfo->imageMemoryBarrierCount});
for(unsigned i=0;i<pDependencyInfo->bufferMemoryBarrierCount && i<64;++i){auto& v=pDependencyInfo->pBufferMemoryBarriers[i];Command("buffer_barrier2",commandBuffer,{ID(v.buffer),v.offset,v.size,v.srcStageMask,v.dstStageMask,v.srcAccessMask,v.dstAccessMask,v.srcQueueFamilyIndex,v.dstQueueFamilyIndex});Use(commandBuffer,Buffer,ID(v.buffer),v.offset,v.size==VK_WHOLE_SIZE?0:v.size);}
for(unsigned i=0;i<pDependencyInfo->imageMemoryBarrierCount && i<64;++i){auto& v=pDependencyInfo->pImageMemoryBarriers[i];Command("image_barrier2",commandBuffer,{ID(v.image),v.srcStageMask,v.dstStageMask,v.srcAccessMask,v.dstAccessMask,v.oldLayout,v.newLayout,v.subresourceRange.aspectMask,v.subresourceRange.baseMipLevel,v.subresourceRange.levelCount,v.subresourceRange.baseArrayLayer,v.subresourceRange.layerCount});Use(commandBuffer,Image,ID(v.image),0,0);}
for(unsigned i=0;i<pDependencyInfo->memoryBarrierCount && i<64;++i){auto& v=pDependencyInfo->pMemoryBarriers[i];Command("memory_barrier2",commandBuffer,{v.srcStageMask,v.dstStageMask,v.srcAccessMask,v.dstAccessMask});}
if(pDependencyInfo->bufferMemoryBarrierCount>64 || pDependencyInfo->imageMemoryBarrierCount>64 || pDependencyInfo->memoryBarrierCount>64)++detail_lost;real_vkCmdPipelineBarrier2(commandBuffer,pDependencyInfo);}
inline PFN_vkCmdBindIndexBuffer real_vkCmdBindIndexBuffer{};
inline void VKAPI_CALL Hook_vkCmdBindIndexBuffer(VkCommandBuffer commandBuffer, VkBuffer buffer, VkDeviceSize offset, VkIndexType indexType){++forwarded;Command("vkCmdBindIndexBuffer",commandBuffer,{ID(buffer),offset,indexType});Use(commandBuffer,Buffer,ID(buffer),offset,0);real_vkCmdBindIndexBuffer(commandBuffer,buffer,offset,indexType);}
inline PFN_vkCmdBindVertexBuffers real_vkCmdBindVertexBuffers{};
inline void VKAPI_CALL Hook_vkCmdBindVertexBuffers(VkCommandBuffer commandBuffer, uint32_t firstBinding, uint32_t bindingCount, const VkBuffer* pBuffers, const VkDeviceSize* pOffsets){++forwarded;for(unsigned i=0;i<bindingCount && i<32;++i){Command("vkCmdBindVertexBuffers",commandBuffer,{firstBinding+i,ID(pBuffers[i]),pOffsets[i]});Use(commandBuffer,Buffer,ID(pBuffers[i]),pOffsets[i],0);}if(bindingCount>32)detail_lost+=bindingCount-32;real_vkCmdBindVertexBuffers(commandBuffer,firstBinding,bindingCount,pBuffers,pOffsets);}
inline PFN_vkCmdBindVertexBuffers2 real_vkCmdBindVertexBuffers2{};
inline void VKAPI_CALL Hook_vkCmdBindVertexBuffers2(VkCommandBuffer commandBuffer, uint32_t firstBinding, uint32_t bindingCount, const VkBuffer* pBuffers, const VkDeviceSize* pOffsets, const VkDeviceSize* pSizes, const VkDeviceSize* pStrides){++forwarded;for(unsigned i=0;i<bindingCount && i<32;++i){Command("vkCmdBindVertexBuffers2",commandBuffer,{firstBinding+i,ID(pBuffers[i]),pOffsets[i],pSizes?pSizes[i]:0,pStrides?pStrides[i]:0});Use(commandBuffer,Buffer,ID(pBuffers[i]),pOffsets[i],pSizes && pSizes[i]!=VK_WHOLE_SIZE?pSizes[i]:0);}if(bindingCount>32)detail_lost+=bindingCount-32;real_vkCmdBindVertexBuffers2(commandBuffer,firstBinding,bindingCount,pBuffers,pOffsets,pSizes,pStrides);}
inline PFN_vkCmdDrawIndirectCount real_vkCmdDrawIndirectCount{};
inline void VKAPI_CALL Hook_vkCmdDrawIndirectCount(VkCommandBuffer commandBuffer, VkBuffer buffer, VkDeviceSize offset, VkBuffer countBuffer, VkDeviceSize countBufferOffset, uint32_t maxDrawCount, uint32_t stride){++forwarded;Work("vkCmdDrawIndirectCount",commandBuffer,{ID(buffer),offset,ID(countBuffer),countBufferOffset,maxDrawCount,stride});Use(commandBuffer,Buffer,ID(buffer),offset,0);Use(commandBuffer,Buffer,ID(countBuffer),countBufferOffset,4);real_vkCmdDrawIndirectCount(commandBuffer,buffer,offset,countBuffer,countBufferOffset,maxDrawCount,stride);}
inline PFN_vkCmdDrawIndexedIndirectCount real_vkCmdDrawIndexedIndirectCount{};
inline void VKAPI_CALL Hook_vkCmdDrawIndexedIndirectCount(VkCommandBuffer commandBuffer, VkBuffer buffer, VkDeviceSize offset, VkBuffer countBuffer, VkDeviceSize countBufferOffset, uint32_t maxDrawCount, uint32_t stride){++forwarded;Work("vkCmdDrawIndexedIndirectCount",commandBuffer,{ID(buffer),offset,ID(countBuffer),countBufferOffset,maxDrawCount,stride});Use(commandBuffer,Buffer,ID(buffer),offset,0);Use(commandBuffer,Buffer,ID(countBuffer),countBufferOffset,4);real_vkCmdDrawIndexedIndirectCount(commandBuffer,buffer,offset,countBuffer,countBufferOffset,maxDrawCount,stride);}
inline PFN_vkCreateBufferView real_vkCreateBufferView{};
inline VkResult VKAPI_CALL Hook_vkCreateBufferView(VkDevice device, const VkBufferViewCreateInfo* pCreateInfo, const VkAllocationCallbacks* pAllocator, VkBufferView* pView){++forwarded;auto rc=real_vkCreateBufferView(device,pCreateInfo,pAllocator,pView);if(rc==VK_SUCCESS){trace.Life(BufferView,ID(*pView),0,true);Link(BufferView,ID(*pView),0,ID(pCreateInfo->buffer));Link(BufferView,ID(*pView),1,GenerationOf(Buffer,ID(pCreateInfo->buffer)));Link(BufferView,ID(*pView),2,pCreateInfo->offset);Link(BufferView,ID(*pView),3,pCreateInfo->range==VK_WHOLE_SIZE?0:pCreateInfo->range);}return rc;}
inline PFN_vkDestroyBufferView real_vkDestroyBufferView{};
inline void VKAPI_CALL Hook_vkDestroyBufferView(VkDevice device, VkBufferView bufferView, const VkAllocationCallbacks* pAllocator){++forwarded;trace.Life(BufferView,ID(bufferView),0,false);real_vkDestroyBufferView(device,bufferView,pAllocator);}
inline PFN_vkAllocateMemory real_vkAllocateMemory{};
inline VkResult VKAPI_CALL Hook_vkAllocateMemory(VkDevice device, const VkMemoryAllocateInfo* pAllocateInfo, const VkAllocationCallbacks* pAllocator, VkDeviceMemory* pMemory){++forwarded;auto rc=real_vkAllocateMemory(device,pAllocateInfo,pAllocator,pMemory);if(rc==VK_SUCCESS)trace.Life(DeviceMemory,ID(*pMemory),pAllocateInfo->allocationSize,true);return rc;}
inline PFN_vkFreeMemory real_vkFreeMemory{};
inline void VKAPI_CALL Hook_vkFreeMemory(VkDevice device, VkDeviceMemory memory, const VkAllocationCallbacks* pAllocator){++forwarded;if(memory)trace.Life(DeviceMemory,ID(memory),0,false);real_vkFreeMemory(device,memory,pAllocator);}
inline PFN_vkBindBufferMemory real_vkBindBufferMemory{};
inline VkResult VKAPI_CALL Hook_vkBindBufferMemory(VkDevice device, VkBuffer buffer, VkDeviceMemory memory, VkDeviceSize memoryOffset){++forwarded;auto rc=real_vkBindBufferMemory(device,buffer,memory,memoryOffset);Row row{};row.name="bind_buffer_memory";row.object=ID(buffer);row.words={ID(memory),memoryOffset,uint64_t(int64_t(rc)),GenerationOf(DeviceMemory,ID(memory)),GenerationOf(Buffer,ID(buffer))};row.count=5;trace.Record(row);if(rc==VK_SUCCESS){Link(Buffer,ID(buffer),5,memoryOffset);Link(Buffer,ID(buffer),6,ID(memory));Link(Buffer,ID(buffer),7,GenerationOf(DeviceMemory,ID(memory)));}return rc;}
inline PFN_vkBindImageMemory real_vkBindImageMemory{};
inline VkResult VKAPI_CALL Hook_vkBindImageMemory(VkDevice device, VkImage image, VkDeviceMemory memory, VkDeviceSize memoryOffset){++forwarded;auto rc=real_vkBindImageMemory(device,image,memory,memoryOffset);Row row{};row.name="bind_image_memory";row.object=ID(image);row.words={ID(memory),memoryOffset,uint64_t(int64_t(rc)),GenerationOf(DeviceMemory,ID(memory)),GenerationOf(Image,ID(image))};row.count=5;trace.Record(row);if(rc==VK_SUCCESS){Link(Image,ID(image),5,memoryOffset);Link(Image,ID(image),6,ID(memory));Link(Image,ID(image),7,GenerationOf(DeviceMemory,ID(memory)));}return rc;}
inline PFN_vkBindBufferMemory2 real_vkBindBufferMemory2{};
inline VkResult VKAPI_CALL Hook_vkBindBufferMemory2(VkDevice device, uint32_t bindInfoCount, const VkBindBufferMemoryInfo* pBindInfos){++forwarded;auto rc=real_vkBindBufferMemory2(device,bindInfoCount,pBindInfos);for(unsigned i=0;i<bindInfoCount;++i){auto& v=pBindInfos[i];Row row{};row.name="bind_buffer_memory2";row.object=ID(v.buffer);row.words={ID(v.memory),v.memoryOffset,uint64_t(int64_t(rc)),GenerationOf(DeviceMemory,ID(v.memory)),GenerationOf(Buffer,ID(v.buffer))};row.count=5;trace.Record(row);if(rc==VK_SUCCESS){Link(Buffer,ID(v.buffer),5,v.memoryOffset);Link(Buffer,ID(v.buffer),6,ID(v.memory));Link(Buffer,ID(v.buffer),7,GenerationOf(DeviceMemory,ID(v.memory)));}}return rc;}
inline PFN_vkBindImageMemory2 real_vkBindImageMemory2{};
inline VkResult VKAPI_CALL Hook_vkBindImageMemory2(VkDevice device, uint32_t bindInfoCount, const VkBindImageMemoryInfo* pBindInfos){++forwarded;auto rc=real_vkBindImageMemory2(device,bindInfoCount,pBindInfos);for(unsigned i=0;i<bindInfoCount;++i){auto& v=pBindInfos[i];Row row{};row.name="bind_image_memory2";row.object=ID(v.image);row.words={ID(v.memory),v.memoryOffset,uint64_t(int64_t(rc)),GenerationOf(DeviceMemory,ID(v.memory)),GenerationOf(Image,ID(v.image))};row.count=5;trace.Record(row);if(rc==VK_SUCCESS){Link(Image,ID(v.image),5,v.memoryOffset);Link(Image,ID(v.image),6,ID(v.memory));Link(Image,ID(v.image),7,GenerationOf(DeviceMemory,ID(v.memory)));}}return rc;}
inline PFN_vkResetDescriptorPool real_vkResetDescriptorPool{};
inline VkResult VKAPI_CALL Hook_vkResetDescriptorPool(VkDevice device, VkDescriptorPool descriptorPool, VkDescriptorPoolResetFlags flags){++forwarded;auto rc=real_vkResetDescriptorPool(device,descriptorPool,flags);if(rc==VK_SUCCESS)InvalidatePool(ID(descriptorPool));return rc;}
inline PFN_vkDestroyDescriptorPool real_vkDestroyDescriptorPool{};
inline void VKAPI_CALL Hook_vkDestroyDescriptorPool(VkDevice device, VkDescriptorPool descriptorPool, const VkAllocationCallbacks* pAllocator){++forwarded;InvalidatePool(ID(descriptorPool));real_vkDestroyDescriptorPool(device,descriptorPool,pAllocator);}
inline PFN_vkResetCommandBuffer real_vkResetCommandBuffer{};
inline VkResult VKAPI_CALL Hook_vkResetCommandBuffer(VkCommandBuffer commandBuffer, VkCommandBufferResetFlags flags){++forwarded;auto rc=real_vkResetCommandBuffer(commandBuffer,flags);if(rc==VK_SUCCESS){auto start=Now();if(trace.Enter()){if(auto* c=ContextLocked(ID(commandBuffer))){auto queue=c->queue;auto tick=c->tick;auto domain=c->domain;*c={ID(commandBuffer),queue,tick,domain};}for(auto& b:bindings)if(b.command==ID(commandBuffer))b={};trace.Leave(start);}}return rc;}
inline PFN_vkCmdClearColorImage real_vkCmdClearColorImage{};
inline void VKAPI_CALL Hook_vkCmdClearColorImage(VkCommandBuffer commandBuffer, VkImage image, VkImageLayout imageLayout, const VkClearColorValue* pColor, uint32_t rangeCount, const VkImageSubresourceRange* pRanges){++forwarded;Command("vkCmdClearColorImage",commandBuffer,{ID(image),imageLayout,pColor->uint32[0],pColor->uint32[1],pColor->uint32[2],pColor->uint32[3],rangeCount});Use(commandBuffer,Image,ID(image),0,0);for(unsigned i=0;i<rangeCount && i<64;++i){auto& v=pRanges[i];Command("clear_subresource",commandBuffer,{v.aspectMask,v.baseMipLevel,v.levelCount,v.baseArrayLayer,v.layerCount});}if(rangeCount>64)detail_lost+=rangeCount-64;real_vkCmdClearColorImage(commandBuffer,image,imageLayout,pColor,rangeCount,pRanges);}
inline PFN_vkCmdBeginRendering real_vkCmdBeginRendering{};
inline void VKAPI_CALL Hook_vkCmdBeginRendering(VkCommandBuffer                   commandBuffer, const VkRenderingInfo*                              pRenderingInfo){++forwarded;Command("vkCmdBeginRendering",commandBuffer,{pRenderingInfo->renderArea.offset.x<0?uint64_t(int64_t(pRenderingInfo->renderArea.offset.x)):uint64_t(pRenderingInfo->renderArea.offset.x),uint64_t(int64_t(pRenderingInfo->renderArea.offset.y)),pRenderingInfo->renderArea.extent.width,pRenderingInfo->renderArea.extent.height,pRenderingInfo->layerCount,pRenderingInfo->viewMask,pRenderingInfo->colorAttachmentCount});for(unsigned i=0;i<pRenderingInfo->colorAttachmentCount && i<8;++i){auto& v=pRenderingInfo->pColorAttachments[i];Command("color_attachment",commandBuffer,{i,ID(v.imageView),v.imageLayout,v.loadOp,v.storeOp,v.resolveMode,ID(v.resolveImageView)});Use(commandBuffer,View,ID(v.imageView),0,0);}for(auto* v:{pRenderingInfo->pDepthAttachment,pRenderingInfo->pStencilAttachment})if(v){Command("depth_stencil_attachment",commandBuffer,{ID(v->imageView),v->imageLayout,v->loadOp,v->storeOp});Use(commandBuffer,View,ID(v->imageView),0,0);}if(pRenderingInfo->colorAttachmentCount>8)detail_lost+=pRenderingInfo->colorAttachmentCount-8;real_vkCmdBeginRendering(commandBuffer,pRenderingInfo);}
inline PFN_vkCmdEndRendering real_vkCmdEndRendering{};
inline void VKAPI_CALL Hook_vkCmdEndRendering(VkCommandBuffer                   commandBuffer){++forwarded;Command("vkCmdEndRendering",commandBuffer,{});real_vkCmdEndRendering(commandBuffer);}
inline PFN_vkGetBufferDeviceAddress real_vkGetBufferDeviceAddress{};
inline VkDeviceAddress VKAPI_CALL Hook_vkGetBufferDeviceAddress(VkDevice device, const VkBufferDeviceAddressInfo* pInfo){++forwarded;auto address=real_vkGetBufferDeviceAddress(device,pInfo);Link(Buffer,ID(pInfo->buffer),4,address);Row row{};row.name="buffer_device_address";row.object=ID(pInfo->buffer);row.generation=GenerationOf(Buffer,ID(pInfo->buffer));row.words={address};row.count=1;trace.Record(row);return address;}
inline PFN_vkGetDeviceProcAddr real_get{};
inline PFN_vkVoidFunction VKAPI_CALL Get(VkDevice device,const char* name){
if(std::strcmp(name,"vkCreateBuffer") == 0 && real_vkCreateBuffer)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCreateBuffer);
if(std::strcmp(name,"vkDestroyBuffer") == 0 && real_vkDestroyBuffer)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkDestroyBuffer);
if(std::strcmp(name,"vkCreateImage") == 0 && real_vkCreateImage)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCreateImage);
if(std::strcmp(name,"vkDestroyImage") == 0 && real_vkDestroyImage)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkDestroyImage);
if(std::strcmp(name,"vkCreateImageView") == 0 && real_vkCreateImageView)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCreateImageView);
if(std::strcmp(name,"vkDestroyImageView") == 0 && real_vkDestroyImageView)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkDestroyImageView);
if(std::strcmp(name,"vkCreateShaderModule") == 0 && real_vkCreateShaderModule)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCreateShaderModule);
if(std::strcmp(name,"vkDestroyShaderModule") == 0 && real_vkDestroyShaderModule)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkDestroyShaderModule);
if(std::strcmp(name,"vkCreateComputePipelines") == 0 && real_vkCreateComputePipelines)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCreateComputePipelines);
if(std::strcmp(name,"vkCreateGraphicsPipelines") == 0 && real_vkCreateGraphicsPipelines)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCreateGraphicsPipelines);
if(std::strcmp(name,"vkDestroyPipeline") == 0 && real_vkDestroyPipeline)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkDestroyPipeline);
if(std::strcmp(name,"vkUpdateDescriptorSets") == 0 && real_vkUpdateDescriptorSets)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkUpdateDescriptorSets);
if(std::strcmp(name,"vkCmdBindPipeline") == 0 && real_vkCmdBindPipeline)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdBindPipeline);
if(std::strcmp(name,"vkCmdBindDescriptorSets") == 0 && real_vkCmdBindDescriptorSets)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdBindDescriptorSets);
if(std::strcmp(name,"vkCmdPushConstants") == 0 && real_vkCmdPushConstants)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdPushConstants);
if(std::strcmp(name,"vkCmdDispatch") == 0 && real_vkCmdDispatch)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdDispatch);
if(std::strcmp(name,"vkCmdDispatchIndirect") == 0 && real_vkCmdDispatchIndirect)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdDispatchIndirect);
if(std::strcmp(name,"vkCmdDraw") == 0 && real_vkCmdDraw)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdDraw);
if(std::strcmp(name,"vkCmdDrawIndexed") == 0 && real_vkCmdDrawIndexed)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdDrawIndexed);
if(std::strcmp(name,"vkCmdDrawIndirect") == 0 && real_vkCmdDrawIndirect)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdDrawIndirect);
if(std::strcmp(name,"vkCmdDrawIndexedIndirect") == 0 && real_vkCmdDrawIndexedIndirect)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdDrawIndexedIndirect);
if(std::strcmp(name,"vkCmdCopyBuffer") == 0 && real_vkCmdCopyBuffer)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdCopyBuffer);
if(std::strcmp(name,"vkCmdFillBuffer") == 0 && real_vkCmdFillBuffer)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdFillBuffer);
if(std::strcmp(name,"vkCmdCopyBufferToImage") == 0 && real_vkCmdCopyBufferToImage)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdCopyBufferToImage);
if(std::strcmp(name,"vkCmdCopyImageToBuffer") == 0 && real_vkCmdCopyImageToBuffer)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdCopyImageToBuffer);
if(std::strcmp(name,"vkCmdCopyImage") == 0 && real_vkCmdCopyImage)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdCopyImage);
if(std::strcmp(name,"vkCmdBlitImage") == 0 && real_vkCmdBlitImage)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdBlitImage);
if(std::strcmp(name,"vkCmdResolveImage") == 0 && real_vkCmdResolveImage)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdResolveImage);
if(std::strcmp(name,"vkCmdPipelineBarrier") == 0 && real_vkCmdPipelineBarrier)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdPipelineBarrier);
if(std::strcmp(name,"vkQueueSubmit") == 0 && real_vkQueueSubmit)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkQueueSubmit);
if(std::strcmp(name,"vkGetSemaphoreCounterValue") == 0 && real_vkGetSemaphoreCounterValue)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkGetSemaphoreCounterValue);
if(std::strcmp(name,"vkAllocateDescriptorSets") == 0 && real_vkAllocateDescriptorSets)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkAllocateDescriptorSets);
if(std::strcmp(name,"vkFreeDescriptorSets") == 0 && real_vkFreeDescriptorSets)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkFreeDescriptorSets);
if(std::strcmp(name,"vkCmdPushDescriptorSetKHR") == 0 && real_vkCmdPushDescriptorSetKHR)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdPushDescriptorSetKHR);
if(std::strcmp(name,"vkCmdPipelineBarrier2") == 0 && real_vkCmdPipelineBarrier2)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdPipelineBarrier2);
if(std::strcmp(name,"vkCmdBindIndexBuffer") == 0 && real_vkCmdBindIndexBuffer)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdBindIndexBuffer);
if(std::strcmp(name,"vkCmdBindVertexBuffers") == 0 && real_vkCmdBindVertexBuffers)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdBindVertexBuffers);
if(std::strcmp(name,"vkCmdBindVertexBuffers2") == 0 && real_vkCmdBindVertexBuffers2)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdBindVertexBuffers2);
if(std::strcmp(name,"vkCmdDrawIndirectCount") == 0 && real_vkCmdDrawIndirectCount)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdDrawIndirectCount);
if(std::strcmp(name,"vkCmdDrawIndexedIndirectCount") == 0 && real_vkCmdDrawIndexedIndirectCount)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdDrawIndexedIndirectCount);
if(std::strcmp(name,"vkCreateBufferView") == 0 && real_vkCreateBufferView)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCreateBufferView);
if(std::strcmp(name,"vkDestroyBufferView") == 0 && real_vkDestroyBufferView)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkDestroyBufferView);
if(std::strcmp(name,"vkAllocateMemory") == 0 && real_vkAllocateMemory)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkAllocateMemory);
if(std::strcmp(name,"vkFreeMemory") == 0 && real_vkFreeMemory)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkFreeMemory);
if(std::strcmp(name,"vkBindBufferMemory") == 0 && real_vkBindBufferMemory)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkBindBufferMemory);
if(std::strcmp(name,"vkBindImageMemory") == 0 && real_vkBindImageMemory)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkBindImageMemory);
if(std::strcmp(name,"vkBindBufferMemory2") == 0 && real_vkBindBufferMemory2)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkBindBufferMemory2);
if(std::strcmp(name,"vkBindImageMemory2") == 0 && real_vkBindImageMemory2)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkBindImageMemory2);
if(std::strcmp(name,"vkBindBufferMemory2KHR") == 0 && real_vkBindBufferMemory2)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkBindBufferMemory2);
if(std::strcmp(name,"vkBindImageMemory2KHR") == 0 && real_vkBindImageMemory2)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkBindImageMemory2);
if(std::strcmp(name,"vkGetSemaphoreCounterValueKHR") == 0 && real_vkGetSemaphoreCounterValue)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkGetSemaphoreCounterValue);
if(std::strcmp(name,"vkCmdPipelineBarrier2KHR") == 0 && real_vkCmdPipelineBarrier2)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdPipelineBarrier2);
if(std::strcmp(name,"vkResetDescriptorPool") == 0 && real_vkResetDescriptorPool)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkResetDescriptorPool);
if(std::strcmp(name,"vkDestroyDescriptorPool") == 0 && real_vkDestroyDescriptorPool)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkDestroyDescriptorPool);
if(std::strcmp(name,"vkResetCommandBuffer") == 0 && real_vkResetCommandBuffer)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkResetCommandBuffer);
if(std::strcmp(name,"vkCmdClearColorImage") == 0 && real_vkCmdClearColorImage)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdClearColorImage);
if(std::strcmp(name,"vkCmdBeginRendering") == 0 && real_vkCmdBeginRendering)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdBeginRendering);
if(std::strcmp(name,"vkCmdEndRendering") == 0 && real_vkCmdEndRendering)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkCmdEndRendering);
if((std::strcmp(name,"vkGetBufferDeviceAddress")==0 || std::strcmp(name,"vkGetBufferDeviceAddressKHR")==0) && real_vkGetBufferDeviceAddress)return reinterpret_cast<PFN_vkVoidFunction>(Hook_vkGetBufferDeviceAddress);
return real_get(device,name);}
template<class Dispatcher> void Install(Dispatcher& d){
if(d.vkCreateBuffer==Hook_vkCreateBuffer)return;
trace.metadata_bytes=sizeof(bindings)+sizeof(contexts);
real_vkCreateBuffer=d.vkCreateBuffer; if(real_vkCreateBuffer)d.vkCreateBuffer=Hook_vkCreateBuffer;
real_vkDestroyBuffer=d.vkDestroyBuffer; if(real_vkDestroyBuffer)d.vkDestroyBuffer=Hook_vkDestroyBuffer;
real_vkCreateImage=d.vkCreateImage; if(real_vkCreateImage)d.vkCreateImage=Hook_vkCreateImage;
real_vkDestroyImage=d.vkDestroyImage; if(real_vkDestroyImage)d.vkDestroyImage=Hook_vkDestroyImage;
real_vkCreateImageView=d.vkCreateImageView; if(real_vkCreateImageView)d.vkCreateImageView=Hook_vkCreateImageView;
real_vkDestroyImageView=d.vkDestroyImageView; if(real_vkDestroyImageView)d.vkDestroyImageView=Hook_vkDestroyImageView;
real_vkCreateShaderModule=d.vkCreateShaderModule; if(real_vkCreateShaderModule)d.vkCreateShaderModule=Hook_vkCreateShaderModule;
real_vkDestroyShaderModule=d.vkDestroyShaderModule; if(real_vkDestroyShaderModule)d.vkDestroyShaderModule=Hook_vkDestroyShaderModule;
real_vkCreateComputePipelines=d.vkCreateComputePipelines; if(real_vkCreateComputePipelines)d.vkCreateComputePipelines=Hook_vkCreateComputePipelines;
real_vkCreateGraphicsPipelines=d.vkCreateGraphicsPipelines; if(real_vkCreateGraphicsPipelines)d.vkCreateGraphicsPipelines=Hook_vkCreateGraphicsPipelines;
real_vkDestroyPipeline=d.vkDestroyPipeline; if(real_vkDestroyPipeline)d.vkDestroyPipeline=Hook_vkDestroyPipeline;
real_vkUpdateDescriptorSets=d.vkUpdateDescriptorSets; if(real_vkUpdateDescriptorSets)d.vkUpdateDescriptorSets=Hook_vkUpdateDescriptorSets;
real_vkCmdBindPipeline=d.vkCmdBindPipeline; if(real_vkCmdBindPipeline)d.vkCmdBindPipeline=Hook_vkCmdBindPipeline;
real_vkCmdBindDescriptorSets=d.vkCmdBindDescriptorSets; if(real_vkCmdBindDescriptorSets)d.vkCmdBindDescriptorSets=Hook_vkCmdBindDescriptorSets;
real_vkCmdPushConstants=d.vkCmdPushConstants; if(real_vkCmdPushConstants)d.vkCmdPushConstants=Hook_vkCmdPushConstants;
real_vkCmdDispatch=d.vkCmdDispatch; if(real_vkCmdDispatch)d.vkCmdDispatch=Hook_vkCmdDispatch;
real_vkCmdDispatchIndirect=d.vkCmdDispatchIndirect; if(real_vkCmdDispatchIndirect)d.vkCmdDispatchIndirect=Hook_vkCmdDispatchIndirect;
real_vkCmdDraw=d.vkCmdDraw; if(real_vkCmdDraw)d.vkCmdDraw=Hook_vkCmdDraw;
real_vkCmdDrawIndexed=d.vkCmdDrawIndexed; if(real_vkCmdDrawIndexed)d.vkCmdDrawIndexed=Hook_vkCmdDrawIndexed;
real_vkCmdDrawIndirect=d.vkCmdDrawIndirect; if(real_vkCmdDrawIndirect)d.vkCmdDrawIndirect=Hook_vkCmdDrawIndirect;
real_vkCmdDrawIndexedIndirect=d.vkCmdDrawIndexedIndirect; if(real_vkCmdDrawIndexedIndirect)d.vkCmdDrawIndexedIndirect=Hook_vkCmdDrawIndexedIndirect;
real_vkCmdCopyBuffer=d.vkCmdCopyBuffer; if(real_vkCmdCopyBuffer)d.vkCmdCopyBuffer=Hook_vkCmdCopyBuffer;
real_vkCmdFillBuffer=d.vkCmdFillBuffer; if(real_vkCmdFillBuffer)d.vkCmdFillBuffer=Hook_vkCmdFillBuffer;
real_vkCmdCopyBufferToImage=d.vkCmdCopyBufferToImage; if(real_vkCmdCopyBufferToImage)d.vkCmdCopyBufferToImage=Hook_vkCmdCopyBufferToImage;
real_vkCmdCopyImageToBuffer=d.vkCmdCopyImageToBuffer; if(real_vkCmdCopyImageToBuffer)d.vkCmdCopyImageToBuffer=Hook_vkCmdCopyImageToBuffer;
real_vkCmdCopyImage=d.vkCmdCopyImage; if(real_vkCmdCopyImage)d.vkCmdCopyImage=Hook_vkCmdCopyImage;
real_vkCmdBlitImage=d.vkCmdBlitImage; if(real_vkCmdBlitImage)d.vkCmdBlitImage=Hook_vkCmdBlitImage;
real_vkCmdResolveImage=d.vkCmdResolveImage; if(real_vkCmdResolveImage)d.vkCmdResolveImage=Hook_vkCmdResolveImage;
real_vkCmdPipelineBarrier=d.vkCmdPipelineBarrier; if(real_vkCmdPipelineBarrier)d.vkCmdPipelineBarrier=Hook_vkCmdPipelineBarrier;
real_vkQueueSubmit=d.vkQueueSubmit; if(real_vkQueueSubmit)d.vkQueueSubmit=Hook_vkQueueSubmit;
real_vkGetSemaphoreCounterValue=d.vkGetSemaphoreCounterValue; if(real_vkGetSemaphoreCounterValue)d.vkGetSemaphoreCounterValue=Hook_vkGetSemaphoreCounterValue;
real_vkAllocateDescriptorSets=d.vkAllocateDescriptorSets; if(real_vkAllocateDescriptorSets)d.vkAllocateDescriptorSets=Hook_vkAllocateDescriptorSets;
real_vkFreeDescriptorSets=d.vkFreeDescriptorSets; if(real_vkFreeDescriptorSets)d.vkFreeDescriptorSets=Hook_vkFreeDescriptorSets;
real_vkCmdPushDescriptorSetKHR=d.vkCmdPushDescriptorSetKHR;if(real_vkCmdPushDescriptorSetKHR)d.vkCmdPushDescriptorSetKHR=Hook_vkCmdPushDescriptorSetKHR;
real_vkCmdPipelineBarrier2=d.vkCmdPipelineBarrier2;if(real_vkCmdPipelineBarrier2)d.vkCmdPipelineBarrier2=Hook_vkCmdPipelineBarrier2;
real_vkCmdBindIndexBuffer=d.vkCmdBindIndexBuffer;if(real_vkCmdBindIndexBuffer)d.vkCmdBindIndexBuffer=Hook_vkCmdBindIndexBuffer;
real_vkCmdBindVertexBuffers=d.vkCmdBindVertexBuffers;if(real_vkCmdBindVertexBuffers)d.vkCmdBindVertexBuffers=Hook_vkCmdBindVertexBuffers;
real_vkCmdBindVertexBuffers2=d.vkCmdBindVertexBuffers2;if(real_vkCmdBindVertexBuffers2)d.vkCmdBindVertexBuffers2=Hook_vkCmdBindVertexBuffers2;
real_vkCmdDrawIndirectCount=d.vkCmdDrawIndirectCount;if(real_vkCmdDrawIndirectCount)d.vkCmdDrawIndirectCount=Hook_vkCmdDrawIndirectCount;
real_vkCmdDrawIndexedIndirectCount=d.vkCmdDrawIndexedIndirectCount;if(real_vkCmdDrawIndexedIndirectCount)d.vkCmdDrawIndexedIndirectCount=Hook_vkCmdDrawIndexedIndirectCount;
real_vkCreateBufferView=d.vkCreateBufferView;if(real_vkCreateBufferView)d.vkCreateBufferView=Hook_vkCreateBufferView;
real_vkDestroyBufferView=d.vkDestroyBufferView;if(real_vkDestroyBufferView)d.vkDestroyBufferView=Hook_vkDestroyBufferView;
real_vkAllocateMemory=d.vkAllocateMemory;if(real_vkAllocateMemory)d.vkAllocateMemory=Hook_vkAllocateMemory;
real_vkFreeMemory=d.vkFreeMemory;if(real_vkFreeMemory)d.vkFreeMemory=Hook_vkFreeMemory;
real_vkBindBufferMemory=d.vkBindBufferMemory;if(real_vkBindBufferMemory)d.vkBindBufferMemory=Hook_vkBindBufferMemory;
real_vkBindImageMemory=d.vkBindImageMemory;if(real_vkBindImageMemory)d.vkBindImageMemory=Hook_vkBindImageMemory;
real_vkBindBufferMemory2=d.vkBindBufferMemory2;if(real_vkBindBufferMemory2)d.vkBindBufferMemory2=Hook_vkBindBufferMemory2;
real_vkBindImageMemory2=d.vkBindImageMemory2;if(real_vkBindImageMemory2)d.vkBindImageMemory2=Hook_vkBindImageMemory2;
real_vkResetDescriptorPool=d.vkResetDescriptorPool;if(real_vkResetDescriptorPool)d.vkResetDescriptorPool=Hook_vkResetDescriptorPool;
real_vkDestroyDescriptorPool=d.vkDestroyDescriptorPool;if(real_vkDestroyDescriptorPool)d.vkDestroyDescriptorPool=Hook_vkDestroyDescriptorPool;
real_vkResetCommandBuffer=d.vkResetCommandBuffer;if(real_vkResetCommandBuffer)d.vkResetCommandBuffer=Hook_vkResetCommandBuffer;
real_vkCmdClearColorImage=d.vkCmdClearColorImage;if(real_vkCmdClearColorImage)d.vkCmdClearColorImage=Hook_vkCmdClearColorImage;
real_vkCmdBeginRendering=d.vkCmdBeginRendering;if(real_vkCmdBeginRendering)d.vkCmdBeginRendering=Hook_vkCmdBeginRendering;
real_vkCmdEndRendering=d.vkCmdEndRendering;if(real_vkCmdEndRendering)d.vkCmdEndRendering=Hook_vkCmdEndRendering;
real_vkGetBufferDeviceAddress=d.vkGetBufferDeviceAddress;if(real_vkGetBufferDeviceAddress)d.vkGetBufferDeviceAddress=Hook_vkGetBufferDeviceAddress;
real_get=d.vkGetDeviceProcAddr;d.vkGetDeviceProcAddr=Get;
}
}
