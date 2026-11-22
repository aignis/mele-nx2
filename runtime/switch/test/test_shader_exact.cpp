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
#include <limits>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <gcn_recompiler.h>
#if defined(__SWITCH__)
#include <switch.h>
#elif defined(_WIN32)
#define NOMINMAX
#include <windows.h>
#endif
#include "../../../renderer/replay/work_profile.h"
#include "../../../renderer/replay/sha256.h"
#include "../../../renderer/replay/shader_package.h"
#include "../../../renderer/replay/pm4_alloc_probe.h"
#include "../../../renderer/replay/capture.h"

static int refresh_request(const char* capture,const char* input,const char* output,bool frozen_guest=true) {
    CapturedShaderRequest original(input);gcn_profile profile{};gcn_runtime_info runtime{};
    auto d=original.desc(profile,runtime,frozen_guest);Capture cap(capture);
    ShaderRequestProbe evidence;evidence.source=[](void* ctx,uint64_t address,void* dst,uint64_t size)->bool {
        const auto& capture=*static_cast<const Capture*>(ctx);
        if(!capture.contains(address,size)) {
            std::ostringstream error;
            error << "probe_uncaptured_read address=0x" << std::hex << address << " bytes=" << std::dec << size;
            throw ShaderPackageError(error.str());
        }
        return capture_read_guest(ctx,address,dst,size);
    };evidence.context=&cap;
    d.read_guest=ShaderRequestProbe::read;d.read_ctx=&evidence;gcn_shader* shader=nullptr;char err[2048]{};
    const auto status=gcn_compile(&d,&shader,err,sizeof err);
    std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> hold(shader,gcn_shader_destroy);
    if(status!=GCN_OK)throw std::runtime_error(err);
    original.check(shader,d);const auto signature=ShaderRequestProbe::resources(shader,d);
    std::vector<uint8_t> b;
    ShaderPackage::str(b,ShaderPackage::key(d));ShaderPackage::str(b,ShaderRequestProbe::variant(shader));
    ShaderPackage::str(b,signature.first);ShaderPackage::str(b,signature.second);
    ShaderPackage::u32(b,d.hw_stage);ShaderPackage::u32(b,d.sw_stage);ShaderPackage::u32(b,d.flags & ~GCN_COMPILE_FROZEN_GUEST);
    ShaderPackage::u32(b,uint32_t(original.regs.size()));ShaderPackage::bytes(b,original.regs.data(),original.regs.size()*4);
    ShaderPackage::u32(b,uint32_t(evidence.reads.size()));
    for(const auto& r:evidence.reads){ShaderPackage::bytes(b,&r.addr,8);ShaderPackage::u32(b,r.size);ShaderPackage::u32(b,r.ok);if(r.ok)ShaderPackage::bytes(b,r.bytes.data(),r.bytes.size());}
    std::ofstream f(output,std::ios::binary|std::ios::trunc);f.write(reinterpret_cast<const char*>(b.data()),b.size());f.close();if(!f)throw std::runtime_error("refresh output");
    printf("REQUEST_REFRESH_PASS input=%s reads=%zu bytes=%zu original_functional_reference=match\n",input,evidence.reads.size(),b.size());
    return 0;
}

int main(int argc,char** argv) {
    try { if(argc==5&&(std::string(argv[1])=="--refresh"||std::string(argv[1])=="--refresh-live"))return refresh_request(argv[2],argv[3],argv[4],std::string(argv[1])!="--refresh-live"); }
    catch(const std::exception& e){printf("REQUEST_REFRESH_FAIL %s\n",e.what());return 1;}
#if defined(__SWITCH__)
    fsdevMountSdmc();freopen("sdmc:/exact.txt","w",stdout);setvbuf(stdout,nullptr,_IONBF,0);
    std::ifstream index("sdmc:/pairs.txt");std::vector<std::string> paths;std::string path;
    while(std::getline(index,path))paths.push_back("sdmc:/requests/"+path);
#else
    std::vector<std::string> paths(argv+1,argv+argc);
#endif
    try {
        if(paths.empty()||paths.size()%2)throw std::runtime_error("requires pairs of requests");
        char err[2048]{};size_t selections=0;
        for(size_t pair=0;pair<paths.size();pair+=2) {
            std::array<CapturedShaderRequest,2> requests{CapturedShaderRequest(paths[pair]),CapturedShaderRequest(paths[pair+1])};
            std::array<gcn_profile,2> profiles{};std::array<gcn_runtime_info,2> runtimes{};
            std::array<gcn_compile_desc,2> desc{requests[0].desc(profiles[0],runtimes[0]),requests[1].desc(profiles[1],runtimes[1])};
            std::array<std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)>,2> refs{{{nullptr,gcn_shader_destroy},{nullptr,gcn_shader_destroy}}};
            std::array<ShaderPackage::Entry,2> entries;
            for(size_t i=0;i<2;++i) {
                gcn_shader* s=nullptr;const auto status=gcn_compile(&desc[i],&s,err,sizeof err);refs[i].reset(s);
                requests[i].memory.require_complete();
                if(status!=GCN_OK)throw std::runtime_error(paths[pair+i]+": "+err);
                requests[i].check(s,desc[i]);
                void* data=nullptr;size_t bytes=0;
                if(gcn_shader_serialize(s,&data,&bytes)!=GCN_OK)throw std::runtime_error("serialize");
                std::unique_ptr<void,decltype(&gcn_free)> memory(data,gcn_free);
                entries[i].key=ShaderPackage::key(desc[i]);entries[i].blob.assign(static_cast<uint8_t*>(data),static_cast<uint8_t*>(data)+bytes);
            }
            for(unsigned reverse=0;reverse<2;++reverse) {
                ShaderPackage package;package.loaded=true;package.no_compile=true;
                package.entries={entries[reverse],entries[1-reverse]};
                const gcn_shader* cached[2]{refs[reverse].get(),refs[1-reverse].get()};
                for(size_t i=0;i<2;++i) {
                    gcn_shader* s=nullptr;
                    if(package.resolve(&desc[i],&s,err,sizeof err)!=GCN_OK)throw std::runtime_error(err);
                    std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> hold(s,gcn_shader_destroy);
                    requests[i].memory.require_complete();requests[i].check(s,desc[i]);
                    const int chosen=gcn_shader_find_compatible(cached,2,desc[i].user_data,desc[i].runtime,desc[i].read_guest,desc[i].read_ctx);
                    requests[i].memory.require_complete();
                    if(chosen<0)throw std::runtime_error("memory cache exact selection missing");
                    requests[i].check(const_cast<gcn_shader*>(cached[chosen]),desc[i]);
                    ++selections;
                }
                if(package.compiles||package.hits!=2)throw std::runtime_error("package selection translated");
            }
            if(pair==0&&desc[0].hw_stage==GCN_HW_CS) {
                if(gcn_shader_is_compatible(refs[0].get(),desc[1].user_data,desc[1].runtime,desc[1].read_guest,desc[1].read_ctx)||
                   gcn_shader_is_compatible(refs[1].get(),desc[0].user_data,desc[0].runtime,desc[0].read_guest,desc[0].read_ctx))
                    throw std::runtime_error("null wildcard pair accepted cross specialization");
            }
            printf("EXACT_PAIR_PASS pair=%zu package_orders=2 memory_orders=2 functional_checks=retained\n",pair/2);
        }
        ShaderRequestProbe recorded;
        recorded.reads.push_back({0x1000,16,false,{}});
        recorded.reads.push_back({0x2000,16,true,std::vector<uint8_t>(16,0)});
        uint8_t bytes[16];
        if(ShaderRequestProbe::read(&recorded,0x1000,bytes,16))throw std::runtime_error("recorded failed read became available");
        if(!ShaderRequestProbe::read(&recorded,0x2000,bytes,16))throw std::runtime_error("recorded null data became unavailable");
        bool rejected=false;try{ShaderRequestProbe::read(&recorded,0x3000,bytes,16);}catch(const ShaderPackageError& e){rejected=std::strstr(e.what(),"probe_uncaptured_read")!=nullptr;}
        if(!rejected)throw std::runtime_error("uncaptured read accepted as guest failure");
        printf("EXACT_SELECTION_PASS pairs=%zu selections=%zu no_translation=1 probe_missing_error=1 recorded_failure=1 null_bytes=1\n",paths.size()/2,selections);
        return 0;
    }catch(const std::exception& e){printf("EXACT_SELECTION_FAIL %s\n",e.what());return 1;}
}
