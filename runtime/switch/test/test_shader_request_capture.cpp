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
#if defined(__SWITCH__)
#include <switch.h>
#elif defined(_WIN32)
#define NOMINMAX
#include <windows.h>
#endif
#include "../../../renderer/replay/work_profile.h"
#include "../../../renderer/replay/sha256.h"
#include "../../../renderer/replay/shader_package.h"

struct NullView {
    gcn_read_guest_fn read;void* context;
    std::vector<std::pair<uint64_t,uint64_t>> table;
    static bool source(void* ctx,uint64_t addr,void* dst,uint64_t n) {
        auto& v=*static_cast<NullView*>(ctx);if(!v.read(v.context,addr,dst,n))return false;
        for(const auto& r:v.table) {
            const auto lo=std::max(addr,r.first),hi=std::min(addr+n,r.first+r.second);
            if(lo<hi)std::memset(static_cast<uint8_t*>(dst)+lo-addr,0,hi-lo);
        }
        return true;
    }
    static void observed(void* ctx,uint64_t addr,uint64_t n) {static_cast<NullView*>(ctx)->table.push_back({addr,n});}
};

int main(int argc,char** argv) {try {
#if defined(__SWITCH__)
    fsdevMountSdmc();freopen("sdmc:/request-result.txt","w",stdout);setvbuf(stdout,nullptr,_IONBF,0);
    const std::string input="sdmc:/request.me1req",prefix="sdmc:/";
#else
    if(argc!=2)return 2;const std::string input=argv[1],prefix="";
#endif
    CapturedShaderRequest source(input);gcn_profile profile{};gcn_runtime_info runtime{};
    auto d=source.desc(profile,runtime);shader_probe_regs=source.regs.data();shader_probe_reg_count=source.regs.size();
    ShaderPackage normal;normal.loaded=true;normal.input="RAM-normal";normal.request_flip=0x100000001ULL;
    gcn_shader* shader=nullptr;char err[2048]{};
    if(normal.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw ShaderPackageError(err);
    std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> first(shader,gcn_shader_destroy);source.check(shader,d);
    ShaderPackage corrupt;corrupt.loaded=true;corrupt.no_compile=true;corrupt.entries=normal.entries;corrupt.entries[0].blob[0]^=1;
    bool blob_rejected=false;try{corrupt.resolve(&d,&shader,err,sizeof err);}catch(const ShaderPackageError&){blob_rejected=true;}
    if(!blob_rejected||shader||corrupt.reasons[ShaderPackage::Blob]!=1||corrupt.reasons[ShaderPackage::IncompatibleVariant]||corrupt.compiles)
        throw ShaderPackageError("blob failure classified as specialization or translated");
    std::vector<uint8_t> foreign;ShaderPackage::str(foreign,ShaderPackage::target());ShaderPackage::str(foreign,"foreign-contract");ShaderPackage::u32(foreign,0);
    std::ofstream bad_file(prefix+"foreign-contract.me1spk",std::ios::binary|std::ios::trunc);const auto foreign_hash=ShaderPackage::digest(foreign.data(),foreign.size());
    bad_file.write("ME1SPK03",8);bad_file.write(foreign_hash.data(),64);bad_file.write(reinterpret_cast<const char*>(foreign.data()),foreign.size());bad_file.close();
    ShaderPackage recovery;recovery.input=prefix+"foreign-contract.me1spk";
    if(recovery.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw ShaderPackageError(err);gcn_shader_destroy(shader);
    if(recovery.reasons[ShaderPackage::Contract]!=1||!recovery.first_requests[ShaderPackage::Contract].complete)
        throw ShaderPackageError("normal contract fallback/capture missing");
    shader=first.get();
    gcn_shader_info info{};gcn_shader_get_info(shader,&info);std::vector<uint32_t> flat(info.flatbuf_size_dw);
    NullView null_view{d.read_guest,d.read_ctx,{}};
    if(!gcn_shader_build_flatbuf_tracked(shader,d.user_data,d.read_guest,d.read_ctx,flat.data(),flat.size(),NullView::observed,&null_view)||null_view.table.empty())throw ShaderPackageError("null control lacks real SRT table");
    if(gcn_shader_is_compatible(shader,d.user_data,d.runtime,NullView::source,&null_view))throw ShaderPackageError("null descriptor wildcard accepted");
    char why[256]{};gcn_shader_explain_mismatch(shader,d.user_data,d.runtime,NullView::source,&null_view,why,sizeof why);
    if(!std::strstr(why,"bitset"))throw ShaderPackageError(std::string("null rejection not demonstrated by bitset: ")+why);
    const auto* request=normal.first_request();
    if(!request||!request->complete||request->regs!=source.regs||request->flip!=0x100000001ULL||normal.request_bytes>normal.request_budget)
        throw ShaderPackageError("RAM capture completeness/limit");
    normal.dump_first_request(prefix+"miss-code.me1req");
    CapturedShaderRequest replay(prefix+"miss-code.me1req");gcn_profile p{};gcn_runtime_info rt{};auto rd=replay.desc(p,rt);
    if(std::memcmp(rd.user_data,d.user_data,64)||rd.code_addr!=d.code_addr||std::memcmp(&rt,&runtime,sizeof rt))throw ShaderPackageError("request state changed");
    if(gcn_compile(&rd,&shader,err,sizeof err)!=GCN_OK)throw ShaderPackageError(err);
    std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> second(shader,gcn_shader_destroy);replay.check(shader,rd);
    // A runtime-only variant has the same primary identity but must miss exact
    // specialization; fallback admits it and a subsequent request must hit it.
    auto changed=runtime;changed.cs.workgroup_size[0]=changed.cs.workgroup_size[0]==32?64:32;auto different=d;different.runtime=&changed;
    if(normal.resolve(&different,&shader,err,sizeof err)!=GCN_OK)throw ShaderPackageError(err);
    gcn_shader_destroy(shader);
    if(!normal.first_requests[ShaderPackage::IncompatibleVariant].complete||normal.reasons[ShaderPackage::IncompatibleVariant]!=1)
        throw ShaderPackageError("variant reason lost");
    normal.dump_request(prefix+"miss-variant.me1req",normal.first_requests[ShaderPackage::IncompatibleVariant]);
    CapturedShaderRequest variant(prefix+"miss-variant.me1req");gcn_profile vp{};gcn_runtime_info vr{};auto vd=variant.desc(vp,vr);
    if(std::memcmp(&vr,&changed,sizeof vr))throw ShaderPackageError("packet runtime override lost");
    if(gcn_compile(&vd,&shader,err,sizeof err)!=GCN_OK)throw ShaderPackageError(err);
    std::unique_ptr<gcn_shader,decltype(&gcn_shader_destroy)> third(shader,gcn_shader_destroy);variant.check(shader,vd);
    const auto compiles=normal.compiles;
    if(normal.resolve(&different,&shader,err,sizeof err)!=GCN_OK||normal.compiles!=compiles)throw ShaderPackageError("new variant hidden");gcn_shader_destroy(shader);
    normal.first_requests[ShaderPackage::MissingCode].transcript.truncated=true;normal.first_requests[ShaderPackage::MissingCode].complete=false;
    normal.dump_request(prefix+"incomplete.me1req",normal.first_requests[ShaderPackage::MissingCode]);
    bool rejected=false;try{CapturedShaderRequest bad(prefix+"incomplete.me1req");}catch(const ShaderPackageError& e){rejected=std::strstr(e.what(),"incomplete")!=nullptr;}
    if(!rejected)throw ShaderPackageError("incomplete capture accepted");
    normal.output=prefix+"capture-package.me1spk";normal.save();
    printf("SHADER_REQUEST_CAPTURE_PASS format=ME1REQ03 code_miss=1 variant_miss=1 contract_fallback=1 blob_reason=1 registers=%zu user_data=16 full_reads=1 runtime_override=1 replay_functional=2 incomplete_rejected=1 null_bitset_rejected=1 RAM_limit=%zu RAM_bytes=%zu DIAG_independent=1\n",source.regs.size(),normal.request_budget,normal.request_bytes);
    return 0;
}catch(const std::exception& e){printf("SHADER_REQUEST_CAPTURE_FAIL %s\n",e.what());return 1;}}
