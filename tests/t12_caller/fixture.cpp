// SPDX-License-Identifier: GPL-2.0-or-later
#include "t12_caller_checkpoint.h"
#include <assert.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>
#define XXH_INLINE_ALL
#include <xxhash.h>
extern "C" {
#include "lift_session.h"
}
using u8 = unsigned char; using u32 = unsigned; using u64 = unsigned long long;
namespace std { template<class T> T min(T a, T b) { return a < b ? a : b; } }
namespace Common { u32 DivCeil(u32 a, u32 b) { return (a+b-1)/b; } }
namespace T8 {
static u8* guest_base;
// Pointer-only seam for the established GuestCast/GuestToHost arena contract.
template<class T> T GuestCast(u64 a) { return a ? reinterpret_cast<T>(guest_base+a) : nullptr; }
}
namespace std {
template<class T> T bit_cast(u64 a) { static_assert(sizeof(T)==sizeof(a)); T t; memcpy(&t,&a,sizeof(t)); return t; }
}
namespace ImageFlagBits { enum { MaybeCpuDirty=1, CpuDirty=2, GpuDirty=4, Dirty=7 }; }
bool True(unsigned n) { return n != 0; } bool False(unsigned n) { return n == 0; }
struct Image {
    unsigned flags = ImageFlagBits::MaybeCpuDirty;
    u64 hash{};
    struct Info {
        u64 guest_address=0x4000000, guest_size=256;
        u32 num_samples=1, num_bits=32;
        struct {u32 width=8,height=8;} size;
        struct {bool is_block=false;} props;
    } info;
};
static Image test_image;
static bool tail;
struct Scanner { void Scan(u64,u64) {} };
#define RENDERER_TRACE ((void)0)
#define TRACE_HINT(...) ((void)0)
class TextureCache { public: Scanner* dirty_scanner=nullptr; void RefreshImage(Image&); };
// REFRESH_PREFIX
namespace Shader { enum class LogicalStage { Compute }; }
struct Info { u64 pgm_hash=0x93159b80; };
struct Program { unsigned dim_x=45,dim_y=26,dim_z=1; };
struct Liverpool { Program program; int regs{}; const Program& GetCsRegs() {return program;} };
static Liverpool liverpool_object; static Liverpool* liverpool=&liverpool_object;
namespace vk { enum class PipelineBindPoint { eCompute }; }
static unsigned dispatched, reset;
struct Command {
    void bindPipeline(vk::PipelineBindPoint,int) const {}
    void dispatch(unsigned,unsigned,unsigned) const {++dispatched;}
};
struct Scheduler { void PopPendingOperations() {} void EndRendering() {} Command CommandBuffer() {return {};} };
struct ComputePipeline {
    Info stage;
    const Info& GetStage(Shader::LogicalStage) const {return stage;}
    void BindResources(int,int,int) const {}
    int Handle() const {return 0;}
};
extern "C" void fixture_notify_return();
struct PipelineCache {
    ComputePipeline pipeline;
    const ComputePipeline* GetComputePipeline() {fixture_notify_return(); return &pipeline;}
};
static unsigned prepare_depth;
struct Guard { Guard(){++prepare_depth;} ~Guard(){--prepare_depth;} }; using ScopedPrepareGuard=Guard;
static bool hle;
class Rasterizer {
public:
    Scheduler scheduler; PipelineCache pipeline_cache; TextureCache texture;
    int set_writes{},buffer_barriers{},push_data{};
    void DispatchDirect();
    bool BindResources(const ComputePipeline*) { texture.RefreshImage(test_image); return true; }
    void ResetBindings() {++reset;}
};
bool ExecuteShaderHLE(const Info&,int,const Program&,Rasterizer&) {return hle;}
struct {void IncDispatch() {}} DebugState;
// DISPATCH_DIRECT
int main(int argc,char** argv) {
    assert(argc==2); hle=!strcmp(argv[1],"hle");
    assert(lift_session_start("session.partial","0123456789abcdef0123456789abcdef",1,2));
    assert(lift_session_attach_fatal("fatal.log"));
    void* guard=mmap((void*)0x4000000,4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);
    assert(guard==(void*)0x4000000);
    T8::guest_base=(u8*)mmap(nullptr,0x4001000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
    assert(T8::guest_base!=MAP_FAILED);
    u8* bytes=T8::guest_base+test_image.info.guest_address;
    for(unsigned i=0;i<256;++i)bytes[i]=(u8)(17+i*13);
    test_image.hash=XXH3_64bits(bytes,256);
    Rasterizer rasterizer; rasterizer.DispatchDirect();
    if(hle) assert(!dispatched && !reset);
    else assert(dispatched==1 && reset==1 && !tail && test_image.flags==0);
    _exit(0);
}
