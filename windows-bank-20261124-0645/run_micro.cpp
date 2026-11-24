unsigned e3_subgroup=8;bool e3_force_fallback=false;unsigned e3_stop=11;
#define main unused_replay_main
#include "renderer/replay/me1_replay_ablation.cpp"
#undef main
int main(int argc,char**argv){try{
 if(argc!=2)return 2;VkContext c;create_vk_context(c);
 VkPhysicalDeviceSubgroupProperties sg{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SUBGROUP_PROPERTIES};VkPhysicalDeviceProperties2 props{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2};props.pNext=&sg;vkGetPhysicalDeviceProperties2(c.physical,&props);
 std::cout<<"DEVICE "<<props.properties.deviceName<<" vendor="<<props.properties.vendorID<<" device="<<props.properties.deviceID<<" driver="<<props.properties.driverVersion<<" subgroup="<<sg.subgroupSize<<"\n";if(sg.subgroupSize!=32)throw std::runtime_error("requires effective subgroup32");
 std::ifstream f(argv[1],std::ios::binary|std::ios::ate);auto n=f.tellg();f.seekg(0);std::vector<uint32_t> spv(size_t(n)/4);f.read((char*)spv.data(),n);
 VkShaderModuleCreateInfo smi{VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO};smi.codeSize=n;smi.pCode=spv.data();VkShaderModule sm{};vk_check(vkCreateShaderModule(c.device,&smi,nullptr,&sm),"module");
 VkDescriptorSetLayoutBinding binding{0,VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1,VK_SHADER_STAGE_COMPUTE_BIT,nullptr};VkDescriptorSetLayoutCreateInfo sli{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_LAYOUT_CREATE_INFO};sli.bindingCount=1;sli.pBindings=&binding;VkDescriptorSetLayout sl{};vk_check(vkCreateDescriptorSetLayout(c.device,&sli,nullptr,&sl),"descriptor layout");
 VkPipelineLayoutCreateInfo pli{VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO};pli.setLayoutCount=1;pli.pSetLayouts=&sl;VkPipelineLayout pl{};vk_check(vkCreatePipelineLayout(c.device,&pli,nullptr,&pl),"pipeline layout");
 VkComputePipelineCreateInfo pi{VK_STRUCTURE_TYPE_COMPUTE_PIPELINE_CREATE_INFO};pi.stage.sType=VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO;pi.stage.stage=VK_SHADER_STAGE_COMPUTE_BIT;pi.stage.module=sm;pi.stage.pName="main";pi.layout=pl;VkPipeline pipeline{};vk_check(vkCreateComputePipelines(c.device,VK_NULL_HANDLE,1,&pi,nullptr,&pipeline),"pipeline");
 VkDescriptorPoolSize ps{VK_DESCRIPTOR_TYPE_STORAGE_BUFFER,1};VkDescriptorPoolCreateInfo dpi{VK_STRUCTURE_TYPE_DESCRIPTOR_POOL_CREATE_INFO};dpi.maxSets=1;dpi.poolSizeCount=1;dpi.pPoolSizes=&ps;VkDescriptorPool dp{};vk_check(vkCreateDescriptorPool(c.device,&dpi,nullptr,&dp),"pool");
 VkDescriptorSetAllocateInfo dai{VK_STRUCTURE_TYPE_DESCRIPTOR_SET_ALLOCATE_INFO};dai.descriptorPool=dp;dai.descriptorSetCount=1;dai.pSetLayouts=&sl;VkDescriptorSet ds{};vk_check(vkAllocateDescriptorSets(c.device,&dai,&ds),"set");
 auto buf=make_buffer(c.device,c.physical,8192,VK_BUFFER_USAGE_STORAGE_BUFFER_BIT,VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT|VK_MEMORY_PROPERTY_HOST_COHERENT_BIT);void* mapped{};vk_check(vkMapMemory(c.device,buf.memory,0,8192,0,&mapped),"map");auto* data=(uint32_t*)mapped;
 VkDescriptorBufferInfo db{buf.buffer,0,8192};VkWriteDescriptorSet wr{VK_STRUCTURE_TYPE_WRITE_DESCRIPTOR_SET};wr.dstSet=ds;wr.descriptorCount=1;wr.descriptorType=VK_DESCRIPTOR_TYPE_STORAGE_BUFFER;wr.pBufferInfo=&db;vkUpdateDescriptorSets(c.device,1,&wr,0,nullptr);
 VkCommandBufferAllocateInfo cai{VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO};cai.commandPool=c.command_pool;cai.level=VK_COMMAND_BUFFER_LEVEL_PRIMARY;cai.commandBufferCount=1;VkCommandBuffer cmd{};vk_check(vkAllocateCommandBuffers(c.device,&cai,&cmd),"cmd");
 std::ofstream out("lanes.tsv");out<<"repeat\tpositive_lane\tlane\tinput\tresult\tslot_value\tpublished_value\tpublication_byte_offset\tsubgroup_lane\tread_lane40\tsubgroup_size\tnum_subgroups\n";
 for(int repeat=0;repeat<3;repeat++)for(int positive:std::vector<int>{-1,8,40}){
  std::fill(data,data+2048,0xcccccccc);for(int l=0;l<64;l++)data[l]=l==positive?1u:uint32_t(-1);for(int l=0;l<64;l++)data[512+l]=1000+l;
  vk_check(vkResetCommandBuffer(cmd,0),"reset");VkCommandBufferBeginInfo bi{VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO};vk_check(vkBeginCommandBuffer(cmd,&bi),"begin");
  vkCmdBindPipeline(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pipeline);vkCmdBindDescriptorSets(cmd,VK_PIPELINE_BIND_POINT_COMPUTE,pl,0,1,&ds,0,nullptr);vkCmdDispatch(cmd,1,1,1);
  VkMemoryBarrier mb{VK_STRUCTURE_TYPE_MEMORY_BARRIER};mb.srcAccessMask=VK_ACCESS_SHADER_WRITE_BIT;mb.dstAccessMask=VK_ACCESS_HOST_READ_BIT;vkCmdPipelineBarrier(cmd,VK_PIPELINE_STAGE_COMPUTE_SHADER_BIT,VK_PIPELINE_STAGE_HOST_BIT,0,1,&mb,0,nullptr,0,nullptr);vk_check(vkEndCommandBuffer(cmd),"end");
  VkSubmitInfo si{VK_STRUCTURE_TYPE_SUBMIT_INFO};si.commandBufferCount=1;si.pCommandBuffers=&cmd;VkFenceCreateInfo fi{VK_STRUCTURE_TYPE_FENCE_CREATE_INFO};VkFence fence{};vk_check(vkCreateFence(c.device,&fi,nullptr,&fence),"fence");vk_check(vkQueueSubmit(c.queue,1,&si,fence),"submit");vk_check(vkWaitForFences(c.device,1,&fence,VK_TRUE,5'000'000'000ULL),"wait5s");vkDestroyFence(c.device,fence,nullptr);
  for(int l=0;l<64;l++)out<<repeat<<'\t'<<positive<<'\t'<<l<<'\t'<<int32_t(data[l])<<'\t'<<data[128+l]<<'\t'<<data[192+l]<<'\t'<<data[256+l]<<'\t'<<data[320+l]<<'\t'<<data[384+l]<<'\t'<<data[448+l]<<'\t'<<data[576+l]<<'\t'<<data[640+l]<<'\n';
 }
 out.close();vkUnmapMemory(c.device,buf.memory);vkDestroyBuffer(c.device,buf.buffer,nullptr);vkFreeMemory(c.device,buf.memory,nullptr);vkDestroyDescriptorPool(c.device,dp,nullptr);vkDestroyPipeline(c.device,pipeline,nullptr);vkDestroyPipelineLayout(c.device,pl,nullptr);vkDestroyDescriptorSetLayout(c.device,sl,nullptr);vkDestroyShaderModule(c.device,sm,nullptr);std::cout<<"COMPLETE 9 cases\n";
 }catch(const std::exception&e){std::cerr<<e.what()<<"\n";return 20;}}
