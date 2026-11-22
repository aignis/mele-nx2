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
using Request = CapturedShaderRequest;
int main(){
    fsdevMountSdmc();freopen("sdmc:/producer.txt","w",stdout);setvbuf(stdout,nullptr,_IONBF,0);
    std::remove("sdmc:/shaders-switch.me1spk");
    try{
        std::ifstream index("sdmc:/requests.txt");if(!index)throw std::runtime_error("missing requests index");
        std::vector<std::string> names;std::string name;while(std::getline(index,name)){if(names.size()>=4096||name.find('/')!=std::string::npos||name.find("..")!=std::string::npos)throw std::runtime_error("request index limit/path");names.push_back(name);}
        if(names.empty())throw std::runtime_error("empty requests index");
        ShaderPackage package;package.loaded=true;package.output="sdmc:/shaders-switch.me1spk";
        std::vector<std::pair<std::string,std::string>> functional_refs;
        size_t generation_compiles=0;
        for(const auto& name:names){
            Request request("sdmc:/requests/"+name);gcn_profile profile{};gcn_runtime_info runtime{};auto d=request.desc(profile,runtime);
            char err[2048]{};gcn_shader* shader=nullptr;++generation_compiles;
            const auto status=gcn_compile(&d,&shader,err,sizeof err);
            std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> hold(shader,gcn_shader_destroy);
            request.memory.require_complete();
            if(status!=GCN_OK)throw std::runtime_error(name+": "+err);
            request.check(shader,d);
            functional_refs.push_back(ShaderRequestProbe::functional_resources(shader,d));
            void* blob=nullptr;size_t size=0;if(gcn_shader_serialize(shader,&blob,&size)!=GCN_OK)throw std::runtime_error("native serialization");
            std::unique_ptr<void,decltype(&gcn_free)> data(blob,gcn_free);
            ShaderPackage::Entry e;e.key=request.key;e.blob.assign(static_cast<uint8_t*>(blob),static_cast<uint8_t*>(blob)+size);package.entries.push_back(std::move(e));
            printf("NATIVE_GENERATED request=%s key=%s blob_bytes=%zu\n",name.c_str(),request.key.c_str(),size);
        }
        package.save();
        ShaderPackage verifier;verifier.loaded=true;verifier.no_compile=true;verifier.load(package.output);
        size_t vi=0;
        for(const auto& name:names){Request request("sdmc:/requests/"+name);gcn_profile profile{};gcn_runtime_info runtime{};auto d=request.desc(profile,runtime);char err[2048]{};gcn_shader* shader=nullptr;
            if(verifier.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error(name+": "+err);
            std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> hold(shader,gcn_shader_destroy);
            request.memory.require_complete();
            /* Package reuse can return the same functional variant from another code address:
             * its pgm_hash (and the SPIR-V OpString that carries it) belongs to the source.
             * Compare the functional signature; the generation pass above already validated
             * the request's stored reference. */
            const auto fsig=ShaderRequestProbe::functional_resources(shader,d);
            if(fsig!=functional_refs[vi++])throw std::runtime_error(name+": native functional resource/flatbuf mismatch");
            printf("NATIVE_RESOLVED request=%s compatible=1 resources=match flatbuf=match\n",name.c_str());
        }
        printf("NATIVE_PACKAGE_PASS target=%s contract=%s generation_compiles=%zu verification_compiles=%llu requests=%zu\n",ShaderPackage::target(),gcn_shader_cache_id(),generation_compiles,(unsigned long long)verifier.compiles,names.size());
        printf("GRAPHICS_PENDING console execution required; compilation and resource checks do not validate pixels\n");return 0;
    }catch(const std::exception& e){std::remove("sdmc:/shaders-switch.me1spk");printf("NATIVE_PACKAGE_FAIL %s\n",e.what());return 1;}
}
