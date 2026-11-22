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
struct Request {
    std::string key,reference_resources,reference_flat;
    gcn_hw_stage hw;gcn_sw_stage sw;uint32_t flags;
    std::vector<uint32_t> regs;ShaderRequestProbe memory;
    explicit Request(const std::string& name){
        std::ifstream f(name,std::ios::binary|std::ios::ate);auto n=f.tellg();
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
struct Relocated {
 Request* request;uint64_t from,to;
 static bool read(void* ctx,uint64_t address,void* dst,uint64_t size){auto& r=*static_cast<Relocated*>(ctx);if(address>=r.to&&address-r.to<0x100000)address=r.from+(address-r.to);return ShaderRequestProbe::read(&r.request->memory,address,dst,size);}
};
struct FooterGate {
 Request* request;uint64_t code;bool blocked=true;
 static bool read(void* ctx,uint64_t address,void* dst,uint64_t size){auto& g=*static_cast<FooterGate*>(ctx);if(g.blocked&&((address>=g.code&&address-g.code<0x100000)||(address<g.code&&size>g.code-address)))return false;return ShaderRequestProbe::read(&g.request->memory,address,dst,size);}
};
struct ReplayReads {
 static bool read(void* context,uint64_t address,void* dst,uint64_t n){auto& t=*static_cast<ShaderPackage::Transcript*>(context);for(const auto& r:t.reads)if(!r.ok&&address==r.address&&n==r.size)return false;for(const auto& r:t.reads)if(r.ok&&address>=r.address&&n<=r.size&&address-r.address<=r.size-n){memcpy(dst,r.bytes.data()+address-r.address,n);return true;}return false;}
};
int main(int argc,char** argv){try{
 if(argc!=3)return 2;Request request(argv[2]);gcn_profile profile{};gcn_runtime_info runtime{};auto d=request.desc(profile,runtime);shader_probe_regs=request.regs.data();shader_probe_reg_count=request.regs.size();
 ShaderPackage package;package.loaded=true;package.no_compile=true;package.load(argv[1]);char err[2048]{};gcn_shader* shader=nullptr;
 if(package.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error(err);gcn_shader_destroy(shader);
 Relocated relocated{&request,d.code_addr,d.code_addr+0x100000000ull};auto moved=d;moved.code_addr=relocated.to;moved.read_guest=Relocated::read;moved.read_ctx=&relocated;
 if(ShaderPackage::key(d)!=ShaderPackage::key(moved))throw std::runtime_error("address in primary identity");
 if(package.resolve(&moved,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error(err);gcn_shader_info info{};gcn_shader_get_info(shader,&info);if(info.code_addr!=moved.code_addr)throw std::runtime_error("shader not relocated");gcn_shader_destroy(shader);
 auto different=runtime;different.cs.workgroup_size[0]=runtime.cs.workgroup_size[0]==64?32:64;auto incompatible=d;incompatible.runtime=&different;
 if(ShaderPackage::key(d)!=ShaderPackage::key(incompatible))throw std::runtime_error("runtime in primary identity");bool rejected=false;
 try{package.resolve(&incompatible,&shader,err,sizeof err);if(shader)gcn_shader_destroy(shader);}catch(const ShaderPackageError&){rejected=true;}
 if(!rejected||package.compiles)throw std::runtime_error("runtime incompatible accepted or compiled");
 if(package.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error("restored variant absent");gcn_shader_destroy(shader);
 if(package.reasons[ShaderPackage::IncompatibleVariant]!=1||package.reasons[ShaderPackage::MissingCode])throw std::runtime_error("miss reason collapsed");
 ShaderPackage fallback;fallback.loaded=true;fallback.input="RAM-only-test";
 if(fallback.resolve(&d,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error(err);gcn_shader_destroy(shader);
 if(fallback.compiles!=1||fallback.entries.size()!=1||!fallback.first_request()->complete||fallback.first_request()->transcript.truncated)throw std::runtime_error("normal fallback/complete RAM request");
 fallback.dump_first_request("first-request.bin");
 auto replay=d;replay.runtime=&fallback.first_request()->runtime;replay.profile=&fallback.first_request()->profile;replay.read_guest=ReplayReads::read;replay.read_ctx=&fallback.first_request()->transcript;std::memcpy(replay.user_data,fallback.first_request()->user_data,64);
 if(gcn_compile(&replay,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error("RAM request not replayable");gcn_shader_destroy(shader);
 if(fallback.resolve(&d,&shader,err,sizeof err)!=GCN_OK||fallback.compiles!=1)throw std::runtime_error("fallback variant not cached");gcn_shader_destroy(shader);
 FooterGate gate{&request,d.code_addr,true};auto unavailable=d;unavailable.read_guest=FooterGate::read;unavailable.read_ctx=&gate;
 ShaderPackage negative;negative.loaded=true;
 auto status=negative.resolve(&unavailable,&shader,err,sizeof err);if(status==GCN_OK||negative.negatives.empty())throw std::runtime_error("failure not negative-cached");
 const auto attempts=negative.compiles;
 if(negative.resolve(&unavailable,&shader,err,sizeof err)!=status||negative.compiles!=attempts||negative.negative_hits!=1)throw std::runtime_error("negative hit missing");
 gate.blocked=false;
 if(negative.resolve(&unavailable,&shader,err,sizeof err)!=GCN_OK||negative.compiles!=attempts+1)throw std::runtime_error("changed guest read hidden by negative");gcn_shader_destroy(shader);
 gate.blocked=true;negative.negative_contract="old-contract";const auto before_contract=negative.compiles;
 if(negative.resolve(&unavailable,&shader,err,sizeof err)==GCN_OK||negative.compiles!=before_contract+1||!negative.negative_invalidations)throw std::runtime_error("contract change did not invalidate");
 const auto old_generation=negative.generation;negative.load(argv[1]);if(negative.generation==old_generation||!negative.negatives.empty())throw std::runtime_error("package load did not invalidate negatives");
 gate.blocked=false;if(negative.resolve(&unavailable,&shader,err,sizeof err)!=GCN_OK)throw std::runtime_error("new package variant hidden");gcn_shader_destroy(shader);
 printf("PACKAGE_NORMAL_PASS fallback=1 RAM_replay=1 positive_reuse=1 negative_reuse=1 changed_read_retries=1 contract_reload=1 package_reload=1\n");
 printf("PACKAGE_CONTRACT_PASS relocation=1 runtime_rejection=1 restoration=1 compiles=0 hits=%llu\n",(unsigned long long)package.hits);return 0;
}catch(const std::exception& e){printf("PACKAGE_CONTRACT_FAIL %s\n",e.what());return 1;}}
