// SPDX-License-Identifier: GPL-2.0-or-later
#pragma once
#include "t1059_shader_capture.h"
#include "t1141_wait.h"
#include <mutex>
#include <sstream>
#include <cstring>
namespace T1172 {
struct Config { uint64_t program{}; uint32_t ordinal{}; };
inline Config Parse(const std::string& s) {
    Config c; unsigned long long p=0; unsigned n=0; char extra;
    if (sscanf(s.c_str(), "%llx %u %c", &p, &n, &extra)!=2 || !p || !n || n>0x3fffffff) return {};
    c.program=p;c.ordinal=n;return c;
}
inline Config Selection() {
    static Config c=[] {
        std::ifstream f("sdmc:/switch/me1-dispatch-capture.cfg");
        std::string s((std::istreambuf_iterator<char>(f)),{});
        return s.size()<=80 ? Parse(s) : Config{};
    }();return c;
}
inline std::mutex mutex;
struct Module { uint64_t program{},variant{}; std::vector<unsigned char> spv; };
struct Pipeline { uint64_t key{},module{}; };
inline std::map<uint64_t,Module> modules;
inline std::map<const void*,Pipeline> pipelines;
inline bool overflow{};
inline void Register(uint64_t handle,uint64_t program,uint64_t variant,const void* data,size_t size) {
    if (!Selection().program || program!=Selection().program) return;
    std::lock_guard lock(mutex);
    if (modules.contains(handle)) return; // Reused preloaded module keeps its actual bytes.
    if(modules.size()>=32 || size>1024*1024 || !size){overflow=true;return;}
    auto* p=(const unsigned char*)data; modules[handle]={program,variant,{p,p+size}};
}
inline void RegisterPipeline(const void* object,uint64_t key,uint64_t module,uint64_t program) {
    if (!Selection().program || program!=Selection().program)return;
    std::lock_guard lock(mutex);
    if(pipelines.size()>=32){overflow=true;return;} pipelines[object]={key,module};
}
inline std::atomic<bool> observing{};
inline std::atomic<unsigned> events{};
inline int (*journal)(const char*,unsigned long){};
inline void Observe(const char* name,uint64_t a=0,uint64_t b=0) {
    if(!observing.load(std::memory_order_acquire))return;
    unsigned seq=events.fetch_add(1);
    if(seq>=256)std::abort(); // Explicit hard bound: never silently truncate.
    char line[256];int n=snprintf(line,sizeof line,"T1172_INTERVAL seq=%u op=%s a=%llu b=%llu\n",seq,name,(unsigned long long)a,(unsigned long long)b);
    if(n<=0 || size_t(n)>=sizeof line || !journal || !journal(line,n))std::abort();
}
struct Slice {uint64_t buffer{},offset{},range{},binding{},adjust{},type{};};
struct Snapshot {uint32_t ordinal{};uint64_t program{},key{},variant{},module{},tick{},cpu_base{};std::vector<unsigned char> spv,push,regs,profile;std::vector<Slice> bindings;uint32_t groups[3]{},ud6{};};
// The reader receives only descriptor-derived offsets. No historical guest address is used.
template<class Invalidate,class Read> bool ReadInputs(const Snapshot& s,uint64_t arena,Invalidate invalidate,Read read,std::vector<std::vector<unsigned char>>& data) {
    if(T1141::durable_success.load(std::memory_order_acquire)!=((uint64_t(s.ordinal)<<2)|T1141::Preparation))return false;
    if(s.bindings.size()!=3 || !arena || !s.tick)return false;
    size_t total=0;
    for(auto b:s.bindings){if(!b.range || b.range>65536 || b.offset>arena || b.range>arena-b.offset || b.adjust>b.range || b.binding>=3)return false;total+=b.range;}
    if(total>65536)return false;
    // Invalidate all descriptors first. No CPU read is allowed after an invalidation failure.
    for(auto b:s.bindings)if(!invalidate(b.offset,b.range))return false;
    data.resize(3);
    const bool minimal = s.program==0xd0b46c74 && s.ud6==256 && s.groups[0]==4 && s.groups[1]==1 && s.groups[2]==1 &&
        s.bindings[0].adjust==0 && s.bindings[1].adjust==0 && s.bindings[2].adjust==0 &&
        T1059::Hash(s.spv.data(),s.spv.size())=="8390449bea82cfc3642117f87ac4077549802ac4";
    if(minimal) {
        if(s.bindings[0].range<4 || s.bindings[1].range<1024 || s.bindings[2].range<1024)return false;
        data[0].resize(4);if(!read(s.bindings[0].offset,data[0].data(),4))return false;
        uint32_t n;memcpy(&n,data[0].data(),4);
        data[1].resize(4*std::min<uint64_t>(256,uint64_t(n)+1));data[2].resize(1024);
        for(size_t i=1;i<3;++i)if(!read(s.bindings[i].offset,data[i].data(),data[i].size()))return false;
    } else {
        for(size_t i=0;i<3;++i){auto b=s.bindings[i];data[i].resize(b.range);if(!read(b.offset,data[i].data(),b.range))return false;}
    }
    return true;
}
// Reuses the 89 writer: O_EXCL, short-write loop, fsync, close, readback and SD directory commit.
// 'complete' is a pre-dispatch input snapshot, never proof of dispatch completion.
inline bool Persist(const std::string& root,const std::string& build,const std::string& run,const Snapshot& s,const std::vector<std::vector<unsigned char>>& bytes) {
    if(root.empty()||build.empty()||run.empty()||bytes.size()!=3)return false;
    T1059::Context writer(nullptr,0,nullptr,0,0);writer.enabled=false;
    writer.dir=root+"/dispatch-input-"+std::to_string(s.ordinal);
    std::error_code ec;if(!std::filesystem::create_directory(writer.dir,ec))return false;
    std::ostringstream meta,hashes;
    meta<<"T1172-v1 pre-dispatch-only\nbuild "<<build<<"\nrun "<<run<<"\ncache "<<T8_CACHE_ID<<"\nprogram "<<s.program<<"\nordinal "<<s.ordinal<<"\nkey "<<s.key<<"\nvariant "<<s.variant<<"\nmodule "<<s.module<<"\npreparation_tick "<<s.tick<<"\nmapped_cpu_base "<<s.cpu_base<<"\ngroups "<<s.groups[0]<<" "<<s.groups[1]<<" "<<s.groups[2]<<"\nvisibility ALL_COMMANDS/MEMORY_WRITE->HOST/HOST_READ; timeline success; invalidate\nlimits 3 buffers, 65536 resource bytes, 1048576 SPIR-V bytes, 256 interval events\ncoverage known exact shader uses N plus consumed source plus full initial destination; otherwise full descriptor spans; guest addresses equal imported offsets on Horizon\nconcurrency guest CPU writers not frozen; snapshot perturbs timing\n";
    auto put=[&](const std::string& name,const std::vector<unsigned char>& v){hashes<<name<<" sha1 "<<T1059::Hash(v.data(),v.size())<<" bytes "<<v.size()<<"\n";return writer.Persist(name,v);};
    if(!put("effective.spv",s.spv)||!put("push.bin",s.push)||!put("cs-regs.bin",s.regs)||!put("profile.bin",s.profile))return false;
    for(size_t i=0;i<3;++i){auto b=s.bindings[i];if(bytes[i].size()>b.range)return false;meta<<"binding "<<b.binding<<" type "<<b.type<<" buffer "<<b.buffer<<" offset "<<b.offset<<" range "<<b.range<<" adjust "<<b.adjust<<" captured "<<bytes[i].size()<<" cpu "<<s.cpu_base+b.offset<<"\n";if(!put("binding-"+std::to_string(b.binding)+".bin",bytes[i]))return false;}
    auto m=meta.str();if(!put("metadata.txt",{m.begin(),m.end()}))return false;
    auto h=hashes.str();if(!writer.Persist("hashes",{h.begin(),h.end()})||!T1059::SyncDirectory(writer.dir))return false;
    if(!writer.Persist("complete",{'1','\n'})){unlink((writer.dir+"/complete").c_str());return false;}
    if(!T1059::SyncDirectory(writer.dir)){unlink((writer.dir+"/complete").c_str());return false;}
    return true;
}
}
