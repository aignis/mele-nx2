// Device-owned pipelines (adapted from 532103f) and optional bounded driver-cache persistence.
inline bool pipeline_cache_logging() {
#if defined(__SWITCH__)
    return lift_diag_enabled();
#else
    return true;
#endif
}
struct PipelineHostMemory {
    std::atomic<uint64_t> live{0},peak{0},allocations{0};
    struct Header { void* raw; size_t bytes; };
    static void* allocate(void* ctx,size_t n,size_t alignment,VkSystemAllocationScope) {
        auto& m=*static_cast<PipelineHostMemory*>(ctx);alignment=std::max(alignment,alignof(Header));
        if(n>SIZE_MAX-alignment-sizeof(Header))return nullptr;
        void* raw=std::malloc(n+alignment+sizeof(Header));if(!raw)return nullptr;
        auto address=(reinterpret_cast<uintptr_t>(raw)+sizeof(Header)+alignment-1)&~uintptr_t(alignment-1);
        auto* h=reinterpret_cast<Header*>(address)-1;h->raw=raw;h->bytes=n;
        const uint64_t now=m.live.fetch_add(n)+n;auto old=m.peak.load();while(now>old&&!m.peak.compare_exchange_weak(old,now)){}
        ++m.allocations;return reinterpret_cast<void*>(address);
    }
    static void release(void* ctx,void* p) {if(!p)return;auto* h=reinterpret_cast<Header*>(p)-1;static_cast<PipelineHostMemory*>(ctx)->live.fetch_sub(h->bytes);std::free(h->raw);}
    static void* reallocate(void* ctx,void* old,size_t n,size_t a,VkSystemAllocationScope scope) {
        if(!n){release(ctx,old);return nullptr;}void* p=allocate(ctx,n,a,scope);if(!p)return nullptr;
        if(old){memcpy(p,old,std::min(n,(reinterpret_cast<Header*>(old)-1)->bytes));release(ctx,old);}return p;
    }
    VkAllocationCallbacks callbacks{this,allocate,reallocate,release,nullptr,nullptr};
};
struct PipelineKey {
    std::string bytes;
    template<class T> void add(const T& v){bytes.append(reinterpret_cast<const char*>(&v),sizeof(v));}
    void words(const uint32_t* p,size_t n){add(uint64_t(n));if(n)bytes.append(reinterpret_cast<const char*>(p),n*4);}
    void bindings(const VkDescriptorSetLayoutCreateInfo& li,const VkPipelineLayoutCreateInfo& pl) {
        add(li.flags);add(li.bindingCount);
        for(uint32_t i=0;i<li.bindingCount;++i){const auto& b=li.pBindings[i];add(b.binding);add(b.descriptorType);add(b.descriptorCount);add(b.stageFlags);}
        add(pl.flags);add(pl.pushConstantRangeCount);
        for(uint32_t i=0;i<pl.pushConstantRangeCount;++i){const auto& p=pl.pPushConstantRanges[i];add(p.stageFlags);add(p.offset);add(p.size);}
    }
    std::string finish(){return ShaderPackage::digest(bytes.data(),bytes.size());}
};
struct PipelineObjects {
    struct Entry { VkPipeline pipeline=VK_NULL_HANDLE;VkPipelineLayout layout=VK_NULL_HANDLE;VkDescriptorSetLayout set=VK_NULL_HANDLE; };
    std::map<std::string,Entry> entries;
    PipelineHostMemory memory;
    uint64_t calls=0,created=0,hits=0,bypasses=0,failures=0,create_ns=0,key_bytes=0,peak_entries=0;
    uint64_t max_entries=[] {const char* p=std::getenv("ME1_PIPELINE_OBJECTS");return std::min<uint64_t>(p?std::strtoull(p,nullptr,10):512,4096);}();
    bool enabled=!std::getenv("ME1_NO_PIPELINE_OBJECTS");
    static void destroy(VkDevice device,const Entry& e,const VkAllocationCallbacks* a){if(e.pipeline)vkDestroyPipeline(device,e.pipeline,a);if(e.layout)vkDestroyPipelineLayout(device,e.layout,a);if(e.set)vkDestroyDescriptorSetLayout(device,e.set,a);}
    template<class Factory> VkPipeline get(VkDevice device,const std::string& key,const VkDescriptorSetLayoutCreateInfo& dli,
             const VkPipelineLayoutCreateInfo& pli,Factory&& factory,bool& retained) {
        retained=false;
        if(enabled){const auto hit=entries.find(key);if(hit!=entries.end()){++hits;retained=true;return hit->second.pipeline;}}
        const bool keep=enabled&&entries.size()<max_entries;
        const VkAllocationCallbacks* a=keep?&memory.callbacks:nullptr;
        Entry e;VkPipelineLayout layout=VK_NULL_HANDLE;
        try {
            if(keep){
                vk_check(vkCreateDescriptorSetLayout(device,&dli,a,&e.set),"pipeline objects descriptor layout");
                auto info=pli;info.pSetLayouts=&e.set;
                vk_check(vkCreatePipelineLayout(device,&info,a,&e.layout),"pipeline objects layout");layout=e.layout;
            }
            const auto start=std::chrono::steady_clock::now();++calls;
            const auto result=factory(layout,a,&e.pipeline);
            create_ns+=std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-start).count();
            if(result!=VK_SUCCESS){++failures;vk_check(result,"pipeline objects create");}++created;
            if(keep){entries.emplace(key,e);key_bytes+=key.size()+sizeof(Entry);peak_entries=std::max<uint64_t>(peak_entries,entries.size());retained=true;}
            else ++bypasses;
            return e.pipeline;
        } catch(...){destroy(device,e,a);throw;}
    }
    void clear(VkDevice d){for(const auto& e:entries)destroy(d,e.second,&memory.callbacks);entries.clear();key_bytes=0;}
    void summary(const char* label)const {
        if(!pipeline_cache_logging())return;
        std::fprintf(stderr,"PIPELINE_OBJECTS %s calls=%llu created=%llu hits=%llu bypasses=%llu failures=%llu create_ns=%llu entries=%zu key_bytes=%llu host_live=%llu host_peak=%llu allocations=%llu\n",label,
            (unsigned long long)calls,(unsigned long long)created,(unsigned long long)hits,(unsigned long long)bypasses,(unsigned long long)failures,(unsigned long long)create_ns,entries.size(),(unsigned long long)key_bytes,
            (unsigned long long)memory.live.load(),(unsigned long long)memory.peak.load(),(unsigned long long)memory.allocations.load());
    }
};
struct DriverPipelineCache {
    std::string path,state="disabled",save_state="disabled";
    VkPhysicalDeviceProperties props{};
    VkPhysicalDeviceIDProperties ids{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ID_PROPERTIES};
    uint64_t loaded_bytes=0,saved_bytes=0,rejected=0,io_failures=0,driver_retries=0;
    size_t cap=[] {const char* p=std::getenv("ME1_PIPELINE_CACHE_BYTES");return size_t(std::min<uint64_t>(p?std::strtoull(p,nullptr,10):32*1024*1024,64*1024*1024));}();
    static bool fault(const char* at){const char* p=std::getenv("ME1_TEST_PIPELINE_IO");return p&&!std::strcmp(p,at);}
    std::vector<uint8_t> read() {
        std::ifstream f(path,std::ios::binary|std::ios::ate);if(!f){state="absent";return {};}
        if(fault("read")){++io_failures;state="io_read";return {};}
        auto n=f.tellg();if(n<140||n>std::streamoff(cap+140)){++rejected;state="size";return {};}
        std::vector<uint8_t> b(static_cast<size_t>(n));f.seekg(0);if(!f.read(reinterpret_cast<char*>(b.data()),b.size())){++io_failures;state="io_read";return {};}
        if(memcmp(b.data(),"ME1VKC02",8)||std::string(reinterpret_cast<char*>(b.data()+8),64)!=ShaderPackage::digest(b.data()+72,b.size()-72)){++rejected;state="integrity";return {};}
        ShaderPackage::Reader r{b,72};
        if(r.u32()!=props.vendorID||r.u32()!=props.deviceID||r.u32()!=props.driverVersion||r.u32()!=props.apiVersion){++rejected;state="identity";return {};}
        uint8_t uuid[VK_UUID_SIZE],device_uuid[VK_UUID_SIZE],driver_uuid[VK_UUID_SIZE];
        r.take(uuid,sizeof(uuid));r.take(device_uuid,sizeof(device_uuid));r.take(driver_uuid,sizeof(driver_uuid));auto bytes=r.u32();
        if(memcmp(uuid,props.pipelineCacheUUID,sizeof(uuid))||memcmp(device_uuid,ids.deviceUUID,sizeof(device_uuid))||memcmp(driver_uuid,ids.driverUUID,sizeof(driver_uuid))||bytes!=b.size()-r.pos||bytes>cap||bytes<sizeof(VkPipelineCacheHeaderVersionOne)){++rejected;state="uuid_size";return {};}
        VkPipelineCacheHeaderVersionOne header{};memcpy(&header,b.data()+r.pos,sizeof(header));
        if(header.headerSize<sizeof(header)||header.headerSize>bytes||header.headerVersion!=VK_PIPELINE_CACHE_HEADER_VERSION_ONE||header.vendorID!=props.vendorID||header.deviceID!=props.deviceID||memcmp(header.pipelineCacheUUID,props.pipelineCacheUUID,VK_UUID_SIZE)){++rejected;state="vk_header";return {};}
        state="loaded";loaded_bytes=bytes;return {b.begin()+r.pos,b.end()};
    }
    void create(VkPhysicalDevice physical,VkDevice device,VkPipelineCache& cache,const VkAllocationCallbacks* a)noexcept try {
        state="disabled";save_state="disabled";loaded_bytes=0;saved_bytes=0;
        ids={VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_ID_PROPERTIES};
        VkPhysicalDeviceProperties2 properties{VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2,&ids};
        vkGetPhysicalDeviceProperties2(physical,&properties);props=properties.properties;
        const char* setting=std::getenv("ME1_PIPELINE_CACHE_FILE");
        path=setting?setting:"";
#if defined(__SWITCH__)
        if(!setting)path="sdmc:/me1/pipelines.vkcache";
#endif
        std::vector<uint8_t> bytes;
        try{if(!path.empty())bytes=read();}catch(...){++io_failures;state="read_exception";}
        VkPipelineCacheCreateInfo ci{VK_STRUCTURE_TYPE_PIPELINE_CACHE_CREATE_INFO};ci.initialDataSize=bytes.size();ci.pInitialData=bytes.empty()?nullptr:bytes.data();
        auto result=!bytes.empty()&&std::getenv("ME1_TEST_PIPELINE_DRIVER_REJECT")?VK_ERROR_INITIALIZATION_FAILED:vkCreatePipelineCache(device,&ci,a,&cache);
        if(result!=VK_SUCCESS&&!bytes.empty()){
            ++driver_retries;state="driver_retry";ci.initialDataSize=0;ci.pInitialData=nullptr;
            result=vkCreatePipelineCache(device,&ci,a,&cache);
        }
        if(result!=VK_SUCCESS){cache=VK_NULL_HANDLE;state="unavailable";}
        if(pipeline_cache_logging())std::fprintf(stderr,"PIPELINE_DISK load=%s bytes=%llu rejected=%llu io=%llu driver_retry=%llu\n",state.c_str(),(unsigned long long)loaded_bytes,(unsigned long long)rejected,(unsigned long long)io_failures,(unsigned long long)driver_retries);
    }
    catch(...){cache=VK_NULL_HANDLE;path.clear();++io_failures;state="unavailable";}
    void save(VkDevice device,VkPipelineCache cache)noexcept try {
        if(path.empty()||!cache)return;
        const std::string temp=path+".tmp";
        try {
            std::vector<uint8_t> data;size_t bytes=0;VkResult result=VK_INCOMPLETE;
            for(unsigned attempt=0;attempt<2&&result==VK_INCOMPLETE;++attempt){
                if(vkGetPipelineCacheData(device,cache,&bytes,nullptr)!=VK_SUCCESS||bytes>cap){save_state="size_or_query";return;}
                data.resize(bytes);result=vkGetPipelineCacheData(device,cache,&bytes,data.data());if(result==VK_SUCCESS)data.resize(bytes);
            }
            if(result!=VK_SUCCESS||data.size()>cap){save_state="incomplete";return;}
            if(data.size()<sizeof(VkPipelineCacheHeaderVersionOne)){save_state="unavailable_data";return;}
            std::vector<uint8_t> body;for(auto v:{props.vendorID,props.deviceID,props.driverVersion,props.apiVersion})ShaderPackage::u32(body,v);
            ShaderPackage::bytes(body,props.pipelineCacheUUID,VK_UUID_SIZE);ShaderPackage::bytes(body,ids.deviceUUID,VK_UUID_SIZE);ShaderPackage::bytes(body,ids.driverUUID,VK_UUID_SIZE);ShaderPackage::u32(body,uint32_t(data.size()));ShaderPackage::bytes(body,data.data(),data.size());
            if(fault("write")){++io_failures;save_state="io_write";return;}
            std::ofstream f(temp,std::ios::binary|std::ios::trunc);auto hash=ShaderPackage::digest(body.data(),body.size());
            f.write("ME1VKC02",8);f.write(hash.data(),64);f.write(reinterpret_cast<const char*>(body.data()),body.size());f.close();
            if(!f){++io_failures;save_state="io_write";std::remove(temp.c_str());return;}
            bool replaced=false;
            if(!fault("rename")){
#if defined(_WIN32)
                replaced=MoveFileExA(temp.c_str(),path.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH)!=0;
#else
                replaced=std::rename(temp.c_str(),path.c_str())==0;
#endif
            }
            if(!replaced){++io_failures;save_state="io_replace";std::remove(temp.c_str());return;}
            saved_bytes=data.size();save_state="saved";
        }catch(...){++io_failures;save_state="save_exception";std::remove(temp.c_str());}
    }
    catch(...){++io_failures;save_state="save_exception";}
    void summary()const{if(!pipeline_cache_logging())return;std::fprintf(stderr,"PIPELINE_DISK save=%s bytes=%llu rejected=%llu io=%llu driver_retry=%llu\n",save_state.c_str(),(unsigned long long)saved_bytes,(unsigned long long)rejected,(unsigned long long)io_failures,(unsigned long long)driver_retries);}
};
