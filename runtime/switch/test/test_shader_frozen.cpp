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

// Stable captured memory: exact reads preserve semantics, live mode keeps snapshots.
using ProbeRead=std::pair<uint64_t,uint64_t>;
static std::vector<uint32_t> compile(const char* path,bool frozen,std::vector<ProbeRead>& reads) {
    CapturedShaderRequest request(path);gcn_profile profile{};gcn_runtime_info runtime{};
    request.flags|=GCN_COMPILE_FROZEN_GUEST; // hostile/stale stored policy bit must not override the caller.
    auto d=request.desc(profile,runtime,frozen);
    if(bool(d.flags&GCN_COMPILE_FROZEN_GUEST)!=frozen)throw std::runtime_error("stored frozen flag overrode requested mode");
    struct Reader {ShaderRequestProbe* memory;std::vector<ProbeRead>* reads;} reader{&request.memory,&reads};
    d.read_ctx=&reader;d.read_guest=[](void* ctx,uint64_t a,void* dst,uint64_t n)->bool {
        auto& r=*static_cast<Reader*>(ctx);r.reads->emplace_back(a,n);
        return ShaderRequestProbe::read(r.memory,a,dst,n);
    };
    gcn_shader* shader=nullptr;char err[2048]{};
    const auto status=gcn_compile(&d,&shader,err,sizeof err);
    std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> hold(shader,gcn_shader_destroy);
    request.memory.require_complete();
    if(status!=GCN_OK)throw std::runtime_error(err);
    request.check(shader,d);
    size_t words=0;const auto* code=gcn_shader_spirv(shader,&words);
    return {code,code+words};
}
int main(int argc,char** argv) {
    try {
        if(argc!=2)throw std::runtime_error("usage: frozen complete_request_for_both_modes");
        std::vector<ProbeRead> live_reads,frozen_reads;
        const auto live=compile(argv[1],false,live_reads),frozen=compile(argv[1],true,frozen_reads);
        if(live!=frozen)throw std::runtime_error("frozen changed SPIR-V on identical input");
        size_t wider=0;
        for(const auto& r:live_reads)if(r.second==256&&std::find(frozen_reads.begin(),frozen_reads.end(),r)==frozen_reads.end())++wider;
        if(!wider)throw std::runtime_error("complete input did not exercise live snapshot reads");
        printf("FROZEN_POLICY stored_flag_cleared=1 live_reads=%zu exact_reads=%zu live_only_chunks=%zu\n",live_reads.size(),frozen_reads.size(),wider);
        CapturedShaderRequest missing(argv[1]);gcn_profile p{};gcn_runtime_info r{};
        auto d=missing.desc(p,r);missing.memory.reads.clear();gcn_shader* bad=nullptr;char err[2048]{};
        gcn_status status=GCN_ERR_READ_CODE;
        try{status=gcn_compile(&d,&bad,err,sizeof err);}
        catch(const ShaderPackageError& e){if(!std::strstr(e.what(),"probe_uncaptured_read"))throw;}
        if(bad)gcn_shader_destroy(bad);
        if(status==GCN_OK||!missing.memory.uncaptured)throw std::runtime_error("exact mode fabricated uncaptured bytes");
        printf("SHADER_FROZEN_PASS identical_spirv=1 original_resources=1 live_snapshot_retained=1 missing_exact_rejected=1\n");return 0;
    }catch(const std::exception& e){printf("SHADER_FROZEN_FAIL %s\n",e.what());return 1;}
}
