// Test evidence: original register state and memory reads from real replay requests.
// Shared by the PC exporter and the hosrun executable; both use ShaderPackage::resolve.
const uint32_t* shader_probe_regs = nullptr;
size_t shader_probe_reg_count = 0;
struct ShaderRequestProbe {
    struct Read { uint64_t addr; uint32_t size; bool ok; std::vector<uint8_t> bytes; };
    std::vector<Read> reads;
    size_t recorded_bytes = 0;
    gcn_read_guest_fn source = nullptr; void* context = nullptr;
    bool uncaptured = false;
    uint64_t uncaptured_address = 0, uncaptured_size = 0;
    void require_complete() const {
        if (!uncaptured) return;
        std::ostringstream error;
        error << "probe_uncaptured_read address=0x" << std::hex << uncaptured_address
              << " bytes=" << std::dec << uncaptured_size;
        throw ShaderPackageError(error.str());
    }
    static bool read(void* ctx, uint64_t a, void* dst, uint64_t n) {
        auto& p=*static_cast<ShaderRequestProbe*>(ctx);
        if (n>1024*1024) throw ShaderPackageError("probe_read_limit");
        if(p.source) {
            if(p.reads.size()>=4096||n>2*1024*1024-p.recorded_bytes)
                throw ShaderPackageError("probe_capture_limit");
            Read r{a,uint32_t(n),p.source(p.context,a,dst,n),{}};
            if(r.ok)r.bytes.assign(static_cast<uint8_t*>(dst),static_cast<uint8_t*>(dst)+n);
            p.recorded_bytes+=r.bytes.size();
            p.reads.push_back(std::move(r));return p.reads.back().ok;
        }
        for(const auto& r:p.reads)if(r.addr==a&&r.size==n&&!r.ok)return false;
        for(const auto& r:p.reads)if(r.ok&&a>=r.addr&&n<=r.size&&a-r.addr<=r.size-n) {
            memcpy(dst,r.bytes.data()+a-r.addr,n);return true;
        }
        if (!p.uncaptured) { p.uncaptured = true; p.uncaptured_address = a; p.uncaptured_size = n; }
        p.require_complete();
        return false; // require_complete throws; never fabricate a guest read failure.
    }
    static void raw(std::vector<uint8_t>& b,const void* p,size_t n){ ShaderPackage::bytes(b,p,n); }
    template<class T> static void value(std::vector<uint8_t>& b,const T& v){ raw(b,&v,sizeof(v)); }
    static std::string variant(gcn_shader* s) {
        void* p=nullptr;size_t n=0;
        if(gcn_shader_serialize(s,&p,&n)!=GCN_OK)throw std::runtime_error("probe serialize failed");
        std::unique_ptr<void,decltype(&gcn_free)> hold(p,gcn_free);return ShaderPackage::digest(p,n);
    }
    static std::pair<std::string,std::string> resources_impl(gcn_shader* s,const gcn_compile_desc& d,bool functional) {
        gcn_shader_info info{};gcn_shader_get_info(s,&info);
        /* Functional signature: pgm_hash (OrbShdr footer/code hash) and code_addr (guest address
         * rebound by Rebind) are not bindings; zero both and keep every other info field, the
         * per-resource bindings/sharps (current d.code_addr) and the flatbuf. */
        if(functional){info.pgm_hash=0;info.code_addr=0;}
        std::vector<uint8_t> b;value(b,info);
        std::vector<uint32_t> flat(info.flatbuf_size_dw);
        const uint32_t flat_ok=gcn_shader_build_flatbuf(s,d.user_data,d.read_guest,d.read_ctx,flat.data(),flat.size());
        value(b,flat_ok);
        for(uint32_t i=0;i<info.num_buffers;++i) {
            gcn_buffer_binding binding{};gcn_shader_get_buffer(s,i,&binding);value(b,binding);
            uint32_t sharp[4]{};uint32_t ok=gcn_shader_fetch_buffer_sharp(s,i,flat.data(),d.code_addr,sharp);value(b,ok);value(b,sharp);
        }
        for(uint32_t i=0;i<info.num_images;++i) {
            gcn_image_binding binding{};gcn_shader_get_image(s,i,&binding);value(b,binding);
            uint32_t sharp[8]{};uint32_t ok=gcn_shader_fetch_image_sharp(s,i,flat.data(),sharp);value(b,ok);value(b,sharp);
        }
        for(uint32_t i=0;i<info.num_samplers;++i) {
            gcn_sampler_binding binding{};gcn_shader_get_sampler(s,i,&binding);value(b,binding);
            uint32_t sharp[4]{};uint32_t ok=gcn_shader_fetch_sampler_sharp(s,i,flat.data(),sharp);value(b,ok);value(b,sharp);
        }
        return {ShaderPackage::digest(b.data(),b.size()),ShaderPackage::digest(flat.data(),flat.size()*4)};
    }
    static std::pair<std::string,std::string> resources(gcn_shader* s,const gcn_compile_desc& d) {
        return resources_impl(s,d,false);
    }
    static std::pair<std::string,std::string> functional_resources(gcn_shader* s,const gcn_compile_desc& d) {
        return resources_impl(s,d,true);
    }
};
std::pair<std::string,std::string> shader_request_resources(gcn_shader* s,const gcn_compile_desc& d) {
    return ShaderRequestProbe::resources(s,d);
}
void shader_probe_record(const gcn_compile_desc& d,gcn_shader* s,const char* override_prefix) {
#if !defined(__SWITCH__)
    const char* prefix=override_prefix?override_prefix:std::getenv("ME1_SHADER_PROBE_PREFIX");if(!prefix)return;
    if(!shader_probe_regs||shader_probe_reg_count>65536)throw std::runtime_error("missing probe registers");
    ShaderRequestProbe reads;reads.source=d.read_guest;reads.context=d.read_ctx;
    auto tracked=d;tracked.read_guest=ShaderRequestProbe::read;tracked.read_ctx=&reads;
    const auto key=ShaderPackage::key(tracked);
    if(!gcn_shader_is_compatible(s,d.user_data,d.runtime,tracked.read_guest,tracked.read_ctx))throw std::runtime_error("compiled probe variant incompatible with its original capture state");
    const auto signatures=ShaderRequestProbe::resources(s,tracked);
    std::vector<uint8_t> b;
    ShaderPackage::str(b,key);ShaderPackage::str(b,ShaderRequestProbe::variant(s));
    ShaderPackage::str(b,signatures.first);ShaderPackage::str(b,signatures.second);
    ShaderPackage::u32(b,uint32_t(d.hw_stage));ShaderPackage::u32(b,uint32_t(d.sw_stage));ShaderPackage::u32(b,d.flags);
    ShaderPackage::u32(b,uint32_t(shader_probe_reg_count));ShaderRequestProbe::raw(b,shader_probe_regs,shader_probe_reg_count*4);
    ShaderPackage::u32(b,uint32_t(reads.reads.size()));
    for(const auto& r:reads.reads) {
        ShaderRequestProbe::value(b,r.addr);ShaderPackage::u32(b,r.size);ShaderPackage::u32(b,r.ok);
        if(r.ok)ShaderRequestProbe::raw(b,r.bytes.data(),r.bytes.size());
    }
    static unsigned id=0;std::ofstream f(std::string(prefix)+std::to_string(id++)+".me1req",std::ios::binary);
    f.write(reinterpret_cast<const char*>(b.data()),b.size());if(!f)throw std::runtime_error("probe write failed");
#else
    (void)d;(void)s;(void)override_prefix;
#endif
}
