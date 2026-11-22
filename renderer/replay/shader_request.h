// Request reader shared by the native producer and contract tests.
struct CapturedShaderRequest {
    std::string key, reference_variant, reference_resources, reference_flat;
    gcn_hw_stage hw{}; gcn_sw_stage sw{}; uint32_t flags{};
    std::vector<uint32_t> regs;
    ShaderRequestProbe memory;
    bool native=false;uint64_t address=0,flip=0;uint32_t user_data[16]{};
    gcn_runtime_info recorded_runtime{};gcn_profile recorded_profile{};
    uint32_t miss_reason=0;

    explicit CapturedShaderRequest(const std::string& path) {
        std::ifstream f(path, std::ios::binary | std::ios::ate);
        const auto n = f.tellg();
        if (!f || n < 0 || n > 4*1024*1024) throw ShaderPackageError("request size");
        std::vector<uint8_t> b(static_cast<size_t>(n)); f.seekg(0);
        if (!f.read(reinterpret_cast<char*>(b.data()), b.size())) throw ShaderPackageError("request read");
        ShaderPackage::Reader r{b};
        if(b.size()>=8&&!std::memcmp(b.data(),"ME1REQ02",8))throw ShaderPackageError("request v2 lacks register evidence");
        native=b.size()>=8&&!std::memcmp(b.data(),"ME1REQ03",8);
        if(native) {
            if(b.size()<72||std::string(reinterpret_cast<const char*>(b.data()+8),64)!=ShaderPackage::digest(b.data()+72,b.size()-72))throw ShaderPackageError("request integrity");
            r.pos=72;
            if(r.str()!=ShaderPackage::target())throw ShaderPackageError("request destination ABI");
            if(r.str()!=gcn_shader_cache_id())throw ShaderPackageError("request translator contract");
            miss_reason=r.u32();const auto complete=r.u32(),attempted=r.u32(),truncated=r.u32();
            if(miss_reason>=ShaderPackage::ReasonCount||complete!=1||attempted!=1||truncated!=0)throw ShaderPackageError("request incomplete evidence");
            hw=static_cast<gcn_hw_stage>(r.u32());sw=static_cast<gcn_sw_stage>(r.u32());flags=r.u32();
            r.take(&address,8);r.take(&flip,8);key=r.str();r.str();
            if(r.u32()!=sizeof(recorded_runtime))throw ShaderPackageError("request runtime ABI size");r.take(&recorded_runtime,sizeof recorded_runtime);
            if(r.u32()!=sizeof(recorded_profile))throw ShaderPackageError("request profile ABI size");r.take(&recorded_profile,sizeof recorded_profile);r.take(user_data,64);
        } else {
            key=r.str(); reference_variant=r.str(); reference_resources=r.str(); reference_flat=r.str();
            hw=static_cast<gcn_hw_stage>(r.u32()); sw=static_cast<gcn_sw_stage>(r.u32()); flags=r.u32();
        }
        if(uint32_t(hw)>GCN_HW_CS||uint32_t(sw)>GCN_SW_COMPUTE)throw ShaderPackageError("request stage");
        auto count=r.u32(); if(count>65536)throw ShaderPackageError("request register limit");
        regs.resize(count); r.take(regs.data(),count*4);
        if(native){reference_resources=r.str();reference_flat=r.str();if(regs.size()<0xd000)throw ShaderPackageError("request register evidence incomplete");}
        count=r.u32(); if(count>4096)throw ShaderPackageError("request read count limit");
        size_t total=0;
        for(uint32_t i=0;i<count;++i) {
            ShaderRequestProbe::Read x{};r.take(&x.addr,8);x.size=r.u32();const auto ok=r.u32();
            if(x.size>1024*1024||ok>1||x.addr>UINT64_MAX-x.size)throw ShaderPackageError("request read range");
            x.ok=ok!=0;if(x.ok){if(x.size>2*1024*1024-total)throw ShaderPackageError("request aggregate read limit");total+=x.size;x.bytes.resize(x.size);r.take(x.bytes.data(),x.size);}
            memory.reads.push_back(std::move(x));
        }
        if(r.pos!=b.size())throw ShaderPackageError("request trailing data");
    }
    gcn_compile_desc desc(gcn_profile& profile,gcn_runtime_info& runtime, bool frozen_guest = true) {
        if(native){profile=recorded_profile;runtime=recorded_runtime;}
        else {gcn_profile_default_metal(&profile);profile.supports_fragment_shader_barycentric=true;}
        gcn_compile_desc d{};d.hw_stage=hw;d.sw_stage=sw;d.flags=(flags & ~GCN_COMPILE_FROZEN_GUEST) | (frozen_guest ? GCN_COMPILE_FROZEN_GUEST : 0);d.profile=&profile;d.runtime=&runtime;
        d.read_guest=ShaderRequestProbe::read;d.read_ctx=&memory;
        if((!native&&!gcn_runtime_info_from_regs(regs.data(),regs.size(),hw,sw,&profile,&runtime))||
           !gcn_stage_from_regs(regs.data(),regs.size(),hw,&d.code_addr,d.user_data))throw ShaderPackageError("request register decode");
        if(native&&(runtime.hw_stage!=hw||runtime.sw_stage!=sw||d.code_addr!=address||std::memcmp(d.user_data,user_data,64)))throw ShaderPackageError("request descriptor/register disagreement");
        std::string actual;
        try {actual=ShaderPackage::key(d);}catch(...){memory.require_complete();throw;}
        memory.require_complete();
        if(actual!=ShaderPackage::primary_key(key))throw ShaderPackageError("request identity mismatch");
        return d;
    }
    void check(gcn_shader* shader,const gcn_compile_desc& d) {
        const bool compatible=gcn_shader_is_compatible(shader,d.user_data,d.runtime,d.read_guest,d.read_ctx);
        memory.require_complete();
        if(!compatible)throw ShaderPackageError("request exact specialization incompatible");
        const auto sig=ShaderRequestProbe::resources(shader,d);memory.require_complete();
        if(reference_resources.empty()||reference_flat.empty())throw ShaderPackageError("request diagnostic only: no successful functional reference");
        if(sig.first!=reference_resources||sig.second!=reference_flat)
            throw ShaderPackageError("request functional resource/flatbuf mismatch resources="+sig.first+"/"+reference_resources+" flatbuf="+sig.second+"/"+reference_flat);
    }
};
