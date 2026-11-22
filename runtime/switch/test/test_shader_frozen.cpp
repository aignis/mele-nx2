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
static std::vector<uint32_t> compile(const char* path,bool frozen,bool expect_missing) {
    CapturedShaderRequest request(path);gcn_profile profile{};gcn_runtime_info runtime{};
    auto d=request.desc(profile,runtime,frozen);gcn_shader* shader=nullptr;char err[2048]{};
    const auto status=gcn_compile(&d,&shader,err,sizeof err);
    std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> hold(shader,gcn_shader_destroy);
    if(expect_missing) {
        if(status==GCN_OK || !request.memory.uncaptured || request.memory.uncaptured_size!=256)
            throw std::runtime_error("live snapshot unexpectedly lost its wider-read policy");
        printf("FROZEN_CONTROL snapshot_missing_address=0x%llx bytes=%llu\n",request.memory.uncaptured_address,request.memory.uncaptured_size);
        return {};
    }
    request.memory.require_complete();
    if(status!=GCN_OK)throw std::runtime_error(err);
    request.check(shader,d);
    size_t words=0;const auto* code=gcn_shader_spirv(shader,&words);
    return {code,code+words};
}
int main(int argc,char** argv) {
    try {
        if(argc!=3)throw std::runtime_error("usage: frozen complete_request partial_transcript");
        const auto live=compile(argv[1],false,false),frozen=compile(argv[1],true,false);
        if(live!=frozen)throw std::runtime_error("frozen changed SPIR-V on identical input");
        compile(argv[2],false,true);compile(argv[2],true,false);
        CapturedShaderRequest missing(argv[2]);gcn_profile p{};gcn_runtime_info r{};
        auto d=missing.desc(p,r);missing.memory.reads.clear();gcn_shader* bad=nullptr;char err[2048]{};
        gcn_status status=GCN_ERR_READ_CODE;
        try{status=gcn_compile(&d,&bad,err,sizeof err);}
        catch(const ShaderPackageError& e){if(!std::strstr(e.what(),"probe_uncaptured_read"))throw;}
        if(bad)gcn_shader_destroy(bad);
        if(status==GCN_OK||!missing.memory.uncaptured)throw std::runtime_error("exact mode fabricated uncaptured bytes");
        printf("SHADER_FROZEN_PASS identical_spirv=1 original_resources=1 live_snapshot_retained=1 missing_exact_rejected=1\n");return 0;
    }catch(const std::exception& e){printf("SHADER_FROZEN_FAIL %s\n",e.what());return 1;}
}
