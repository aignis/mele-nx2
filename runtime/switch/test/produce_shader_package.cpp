// Produce Switch-native blobs on a PC using hosrun and the reproducible Switch archive.
// Register state and memory-read evidence come from actual replay requests. No Vulkan.
#if !defined(__SWITCH__)
#error Compile this producer with the Switch toolchain and execute under hosrun.
#endif
#include <switch.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <memory>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <gcn_recompiler.h>
#include "../../../renderer/replay/work_profile.h"
#include "../../../renderer/replay/sha256.h"
#include "../../../renderer/replay/shader_package.h"
struct Request {
    std::string key,reference_resources,reference_flat;
    gcn_hw_stage hw;gcn_sw_stage sw;uint32_t flags;
    std::vector<uint32_t> regs;ShaderRequestProbe memory;
    explicit Request(const std::string& name){
        std::ifstream f("sdmc:/requests/"+name,std::ios::binary|std::ios::ate);auto n=f.tellg();
        if(!f||n<0||n>4*1024*1024)throw std::runtime_error("request size");
        std::vector<uint8_t>b(static_cast<size_t>(n));f.seekg(0);if(!f.read(reinterpret_cast<char*>(b.data()),b.size()))throw std::runtime_error("request read");ShaderPackage::Reader r{b};
        key=r.str();r.str();reference_resources=r.str();reference_flat=r.str();
        hw=static_cast<gcn_hw_stage>(r.u32());sw=static_cast<gcn_sw_stage>(r.u32());flags=r.u32();
        auto count=r.u32();if(count>65536)throw std::runtime_error("register count");regs.resize(count);r.take(regs.data(),count*4);
        count=r.u32();if(count>4096)throw std::runtime_error("memory-read count");
        for(uint32_t i=0;i<count;++i){ShaderRequestProbe::Read x{};r.take(&x.addr,8);x.size=r.u32();x.ok=r.u32()!=0;if(x.size>1024*1024)throw std::runtime_error("memory-read size");if(x.ok){x.bytes.resize(x.size);r.take(x.bytes.data(),x.size);}memory.reads.push_back(std::move(x));}
        if(r.pos!=b.size())throw std::runtime_error("request trailing data");
    }
    gcn_compile_desc desc(gcn_profile& p,gcn_runtime_info& runtime){
        gcn_profile_default_metal(&p);p.supports_fragment_shader_barycentric=true;
        gcn_compile_desc d{};d.hw_stage=hw;d.sw_stage=sw;d.flags=flags;d.profile=&p;d.runtime=&runtime;d.read_guest=ShaderRequestProbe::read;d.read_ctx=&memory;
        if(!gcn_runtime_info_from_regs(regs.data(),regs.size(),hw,sw,&p,&runtime)||!gcn_stage_from_regs(regs.data(),regs.size(),hw,&d.code_addr,d.user_data))throw std::runtime_error("register decode");
        if(ShaderPackage::key(d)!=ShaderPackage::primary_key(key))throw std::runtime_error("GCN/runtime/profile identity mismatch");return d;
    }
    void check(gcn_shader* s,const gcn_compile_desc& d){
        if(!gcn_shader_is_compatible(s,d.user_data,d.runtime,d.read_guest,d.read_ctx))throw std::runtime_error("native variant not compatible");
        const auto sig=ShaderRequestProbe::resources(s,d);
        if(sig.first!=reference_resources||sig.second!=reference_flat)throw std::runtime_error("native resource/flatbuf mismatch");
    }
};
int main(){
    fsdevMountSdmc();freopen("sdmc:/producer.txt","w",stdout);setvbuf(stdout,nullptr,_IONBF,0);
    std::remove("sdmc:/shaders-switch.me1spk");
    try{
        std::ifstream index("sdmc:/requests.txt");if(!index)throw std::runtime_error("missing requests index");
        std::vector<std::string> names;std::string name;while(std::getline(index,name)){if(names.size()>=4096||name.find('/')!=std::string::npos||name.find("..")!=std::string::npos)throw std::runtime_error("request index limit/path");names.push_back(name);}
        if(names.empty())throw std::runtime_error("empty requests index");
        ShaderPackage package;package.loaded=true;package.output="sdmc:/shaders-switch.me1spk";
        size_t generation_compiles=0;
        for(const auto& name:names){
            Request request(name);gcn_profile profile{};gcn_runtime_info runtime{};auto d=request.desc(profile,runtime);
            char err[2048]{};gcn_shader* shader=nullptr;++generation_compiles;
            if(gcn_compile(&d,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error(name+": "+err);
            std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> hold(shader,gcn_shader_destroy);request.check(shader,d);
            void* blob=nullptr;size_t size=0;if(gcn_shader_serialize(shader,&blob,&size)!=GCN_OK)throw std::runtime_error("native serialization");
            std::unique_ptr<void,decltype(&gcn_free)> data(blob,gcn_free);
            ShaderPackage::Entry e;e.key=request.key;e.blob.assign(static_cast<uint8_t*>(blob),static_cast<uint8_t*>(blob)+size);package.entries.push_back(std::move(e));
            printf("NATIVE_GENERATED request=%s key=%s blob_bytes=%zu\n",name.c_str(),request.key.c_str(),size);
        }
        package.save();
        ShaderPackage verifier;verifier.loaded=true;verifier.no_compile=true;verifier.load(package.output);
        for(const auto& name:names){Request request(name);gcn_profile profile{};gcn_runtime_info runtime{};auto d=request.desc(profile,runtime);char err[2048]{};gcn_shader* shader=nullptr;
            if(verifier.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error(name+": "+err);
            std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> hold(shader,gcn_shader_destroy);request.check(shader,d);
            printf("NATIVE_RESOLVED request=%s compatible=1 resources=match flatbuf=match\n",name.c_str());
        }
        printf("NATIVE_PACKAGE_PASS target=%s contract=%s generation_compiles=%zu verification_compiles=%llu requests=%zu\n",ShaderPackage::target(),gcn_shader_cache_id(),generation_compiles,(unsigned long long)verifier.compiles,names.size());
        printf("GRAPHICS_PENDING console execution required; compilation and resource checks do not validate pixels\n");return 0;
    }catch(const std::exception& e){std::remove("sdmc:/shaders-switch.me1spk");printf("NATIVE_PACKAGE_FAIL %s\n",e.what());return 1;}
}
