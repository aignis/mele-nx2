#define main e3_original_replay_main
#include "renderer/replay/me1_replay.cpp"
#undef main
#include <filesystem>
int main(int argc, char** argv) {
 try {
  if (argc != 4) return 2;
  const unsigned idx=std::stoul(argv[2]); const bool fallback=std::stoul(argv[3])!=0;
  Capture cap(argv[1]); Stats stats; ReplayState state; state.max_draws=1; state.regs[0xa202]=0x10;
  for(const auto& sub: cap.submits) process_dcb(cap.dwords(sub.dcb,sub.dcb_bytes),stats,state);
  const auto& snap=state.dispatches.at(idx);
  VkContext ctx; create_vk_context(ctx);
  VkPhysicalDeviceSubgroupProperties sg{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SUBGROUP_PROPERTIES};
  VkPhysicalDeviceProperties2 props{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2};props.pNext=&sg;
  vkGetPhysicalDeviceProperties2(ctx.physical,&props);
  std::cout<<"E3_DEVICE "<<props.properties.deviceName<<" vendor="<<props.properties.vendorID<<" device="<<props.properties.deviceID<<" driver="<<props.properties.driverVersion<<" subgroup="<<sg.subgroupSize<<"\n";
  gcn_profile profile{};gcn_profile_default_metal(&profile);profile.subgroup_size=sg.subgroupSize;
  gcn_runtime_info rt{};uint64_t addr=0;uint32_t ud[16]{};
  if(!gcn_runtime_info_from_regs(snap.regs.data(),snap.regs.size(),GCN_HW_CS,GCN_SW_COMPUTE,&profile,&rt)||!gcn_stage_from_regs(snap.regs.data(),snap.regs.size(),GCN_HW_CS,&addr,ud))return 3;
  std::filesystem::create_directories("ir/dumps");gcn_set_dump_dir("ir");gcn_set_log_level(0);
  gcn_compile_desc desc{};desc.hw_stage=GCN_HW_CS;desc.sw_stage=GCN_SW_COMPUTE;desc.code_addr=addr;desc.runtime=&rt;desc.profile=&profile;desc.read_guest=capture_read_guest;desc.read_ctx=&cap;desc.flags=GCN_COMPILE_ALLOW_NO_FOOTER|(fallback?GCN_COMPILE_WAVE64_FALLBACK:0);std::memcpy(desc.user_data,ud,sizeof(ud));
  std::cout<<"E3_INPUT dispatch="<<idx<<" code=0x"<<std::hex<<addr<<std::dec<<" fallback="<<fallback<<" cache=NONE ud=";for(auto x:ud)std::cout<<std::hex<<x<<",";std::cout<<std::dec<<"\n";
  gcn_shader* shader=nullptr;char error[8192]{};const auto status=gcn_compile(&desc,&shader,error,sizeof(error));
  std::cout<<"E3_COMPILE status="<<int(status)<<" diagnostic="<<error<<"\n";
  if(status!=GCN_OK)return 10;
  size_t words=0;const auto* spv=gcn_shader_spirv(shader,&words);std::ofstream out("module.spv",std::ios::binary);out.write(reinterpret_cast<const char*>(spv),words*4);out.close();
  gcn_shader_info info{};gcn_shader_get_info(shader,&info);std::cout<<"E3_INFO words="<<words<<" unpredicated="<<info.unpredicated_wave_regions<<" buffers="<<info.num_buffers<<" images="<<info.num_images<<"\n";gcn_shader_destroy(shader);
  return 0;
 }catch(const std::exception& e){std::cerr<<"E3_EXCEPTION "<<e.what()<<"\n";return 20;}
}
