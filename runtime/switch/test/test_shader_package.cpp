// clang-format off
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <gcn_recompiler.h>
#include <iomanip>
#include <iostream>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#if defined(__SWITCH__)
#include <switch.h>
#endif
#include <vector>
#if defined(_WIN32)
#define NOMINMAX
#include <windows.h>
#endif
#include "../../../renderer/replay/work_profile.h"
#include "../../../renderer/replay/sha256.h"
#include "../../../renderer/replay/shader_package.h"
// clang-format on
// The same package reader and exact candidate archive, under hosrun. No Vulkan
// or compilation.
int main(int argc,char** argv) {
#if defined(__SWITCH__)
  const std::string root="sdmc:";
  const char* arch="AARCH64";
  fsdevMountSdmc();
  freopen("sdmc:/package-result.txt", "w", stdout);
  setvbuf(stdout, nullptr, _IONBF, 0);
#else
  if(argc!=2)return 2;
  const std::string root=argv[1];
  const char* arch="PC";
#endif
  try {
    g_shader_package.loaded = true;
    g_shader_package.load(root+"/shaders.me1spk",true);
    g_shader_package.inspect(true);
    size_t checked = 0;
    for (const auto &e : g_shader_package.entries) {
      char err[512]{};
      gcn_shader *s = nullptr;
      if (gcn_shader_deserialize(e.blob.data(), e.blob.size(), 0, &s, err,
                                 sizeof err) != GCN_OK)
        throw std::runtime_error(err);
      std::unique_ptr<gcn_shader, decltype(&gcn_shader_destroy)> hold(
          s, gcn_shader_destroy);
      void *data = nullptr;
      size_t size = 0;
      if (gcn_shader_serialize(s, &data, &size) != GCN_OK)
        throw std::runtime_error("reserialize failed");
      std::unique_ptr<void, decltype(&gcn_free)> bytes(data, gcn_free);
      if (size != e.blob.size() || memcmp(data, e.blob.data(), size))
        throw std::runtime_error("ABI roundtrip differs");
      size_t words = 0;
      const auto *spv = gcn_shader_spirv(s, &words);
      gcn_shader_info info{};
      gcn_shader_get_info(s, &info);
      if (!spv || !words)
        throw std::runtime_error("empty SPIR-V");
      printf("ROUNDTRIP %zu words=%zu buffers=%u images=%u samplers=%u\n",
             checked++, words, info.num_buffers, info.num_images,
             info.num_samplers);
    }
    size_t resolved=0;
    std::ifstream index(root+"/requests.txt");
    if(!index)throw std::runtime_error("missing captured resolver requests");
    std::string name;
    while(std::getline(index,name)) {
        std::ifstream f(root+"/requests/"+name,std::ios::binary|std::ios::ate);
        const auto size=f.tellg();
        if(!f||size<0||size>4*1024*1024)throw std::runtime_error("request size");
        std::vector<uint8_t> bytes(static_cast<size_t>(size));f.seekg(0);f.read(reinterpret_cast<char*>(bytes.data()),bytes.size());
        ShaderPackage::Reader r{bytes};
        auto key=r.str(),variant=r.str(),resources=r.str(),flat=r.str();
        auto hw=static_cast<gcn_hw_stage>(r.u32());auto sw=static_cast<gcn_sw_stage>(r.u32());auto flags=r.u32();
        auto n=r.u32();if(n>65536)throw std::runtime_error("request registers limit");
        std::vector<uint32_t> regs(n);r.take(regs.data(),n*4);
        ShaderRequestProbe memory;
        n=r.u32();if(n>4096)throw std::runtime_error("request reads limit");
        for(uint32_t i=0;i<n;++i) {
            ShaderRequestProbe::Read read{};r.take(&read.addr,8);read.size=r.u32();read.ok=r.u32()!=0;
            if(read.size>1024*1024)throw std::runtime_error("request read size");
            if(read.ok){read.bytes.resize(read.size);r.take(read.bytes.data(),read.size);}memory.reads.push_back(std::move(read));
        }
        if(r.pos!=bytes.size())throw std::runtime_error("request trailing bytes");
        gcn_profile profile{};gcn_profile_default_metal(&profile);profile.supports_fragment_shader_barycentric=true;
        gcn_runtime_info runtime{};
        gcn_compile_desc d{};d.hw_stage=hw;d.sw_stage=sw;d.flags=flags;d.profile=&profile;d.runtime=&runtime;
        d.read_guest=ShaderRequestProbe::read;d.read_ctx=&memory;
        if(!gcn_runtime_info_from_regs(regs.data(),regs.size(),hw,sw,&profile,&runtime)||!gcn_stage_from_regs(regs.data(),regs.size(),hw,&d.code_addr,d.user_data))throw std::runtime_error("request register decode failed");
        const auto actual_key=ShaderPackage::key(d);
        if(actual_key!=ShaderPackage::primary_key(key))throw std::runtime_error("PC/AArch64 key mismatch "+name+" expected="+key+" actual="+actual_key);
        g_shader_package.no_compile=true;
        char err[512]{};gcn_shader* shader=nullptr;
        try {
            if(g_shader_package.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error(err);
        } catch(const ShaderPackageError&) {
            for(const auto& e:g_shader_package.entries)if(e.key==key) {
                gcn_shader* candidate=nullptr;
                if(gcn_shader_deserialize(e.blob.data(),e.blob.size(),d.code_addr,&candidate,err,sizeof err)!=GCN_OK)throw std::runtime_error(err);
                gcn_shader_explain_mismatch(candidate,d.user_data,d.runtime,d.read_guest,d.read_ctx,err,sizeof err);
                const auto sig=ShaderRequestProbe::resources(candidate,d);
                printf("MISMATCH %s reason=%s resources=%s/%s flatbuf=%s/%s\n",name.c_str(),err,sig.first.c_str(),resources.c_str(),sig.second.c_str(),flat.c_str());
                gcn_shader_destroy(candidate);
            }
            throw;
        }
        std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> hold(shader,gcn_shader_destroy);
        if(ShaderRequestProbe::variant(shader)!=variant)throw std::runtime_error("variant mismatch "+name);
        const auto signature=ShaderRequestProbe::resources(shader,d);
        if(signature.first!=resources)throw std::runtime_error("resources mismatch "+name+" expected="+resources+" actual="+signature.first);
        if(signature.second!=flat)throw std::runtime_error("flatbuf mismatch "+name);
        printf("RESOLVER %zu stage=%u key=%s variant=%s resources=%s flatbuf=%s\n",resolved++,unsigned(hw),key.c_str(),variant.c_str(),resources.c_str(),flat.c_str());
    }
    if(resolved<checked||g_shader_package.compiles)throw std::runtime_error("incomplete real resolver coverage");
    printf("%s_RESOLVER_PASS requests=%zu compiles=%llu\n",arch,resolved,(unsigned long long)g_shader_package.compiles);
    printf("%s_PACKAGE_PASS entries=%zu gcn_compile=0\n", arch, checked);
    return 0;
  } catch (const std::exception &e) {
    printf("AARCH64_PACKAGE_FAIL %s\n", e.what());
    return 1;
  }
}