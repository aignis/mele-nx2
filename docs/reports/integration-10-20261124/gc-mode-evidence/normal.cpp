#include "lift_gc_mode.h"
#include "lift_gc_submit.h"
#include "common/scope_exit.h"
#include <atomic>
#include <cstdlib>
#include <cstdio>
#include <cassert>
#include <cstdint>
#include <algorithm>
using u64=uint64_t;using u32=uint32_t;
static std::atomic_flag t8_submit_lock=ATOMIC_FLAG_INIT;
static LiftGcSubmitSample t8_submit_work{},t8_submit_latest{};
static bool t8_submit_valid;
static u64 t8_dma_marked_count,t8_dma_marked_bytes;
static unsigned publications;
template<class T>void T8TraceEmit(unsigned,u64,const T&){++publications;}
struct Buffer{bool is_picked=false,dma_exposed=false;u64 trace_lru_tick=0;u64 CpuAddr()const{return 0;}u64 SizeBytes()const{return 32768;}};
using BufferId=unsigned;
struct Slots{Buffer items[2];const Buffer&operator[](unsigned i)const{return items[i];}};
struct Lru{template<class F>void ForEachItemBelow(u64,F&&f){for(unsigned i=0;i<2;i++)f(i);}};
struct Tracker{bool IsRegionGpuModified(u64,u64){return false;}bool IsRegionCpuModified(u64,u64){return false;}};
struct Ranges{bool Intersects(u64,u64){return false;}};
struct Textures{bool HasGpuModifiedImageInRegion(u64,u64){return false;}};
struct Instance{bool CanReportMemoryUsage(){return false;}u64 GetDeviceMemoryUsage(){return 0;}};
struct BufferCache{Instance instance;Slots slot_buffers;Lru lru_cache;Tracker tracker,*memory_tracker=&tracker;Ranges gpu_modified_ranges;Textures texture_cache;u64 gc_tick=0,total_used_memory=4096,critical_gc_memory=2000,trigger_gc_memory=1000;unsigned selected=0;void RunGarbageCollector();};
extern "C" int lift_vc_gc_submit_snapshot(LiftGcSubmitSample *out) {
    if (!out) return 0;
    if (t8_submit_lock.test_and_set(std::memory_order_acquire)) return -2;
    const bool valid = t8_submit_valid;
    if (valid) *out = t8_submit_latest;
    t8_submit_lock.clear(std::memory_order_release);
    return valid ? 1 : 0;
}
void BufferCache::RunGarbageCollector() {
#ifdef T8_GC_PREVENTIVE
    if (instance.CanReportMemoryUsage()) total_used_memory = instance.GetDeviceMemoryUsage();
    auto& sample = t8_submit_work;
    sample.version = LIFT_GC_SUBMIT_VERSION;
    sample.size = sizeof(sample);
    sample.submit = gc_tick;
    sample.age_period_submits = 32;
    sample.dma_marked_count = std::exchange(t8_dma_marked_count, 0);
    sample.dma_marked_bytes = std::exchange(t8_dma_marked_bytes, 0);
    sample.evicted_bytes = sample.evicted_count = sample.omitted_bytes = sample.omitted_count = 0;
    for (auto& bytes : sample.omitted_reason_bytes) bytes = 0;
    if (gc_tick % 32 == 0) {
        sample.age_sample_submit = gc_tick;
        sample.age_threshold = std::min<u64>(total_used_memory >= critical_gc_memory ? 80 : 160, gc_tick);
#ifdef T8_BUFFER_GC_HOST_TEST
        if (std::getenv("T8_FORCE_BUFFER_GC")) sample.age_threshold = 0;
#endif
        for (auto& bytes : sample.age_bytes) bytes = 0;
        sample.eligible_clean_bytes = sample.eligible_clean_count = 0;
        lru_cache.ForEachItemBelow(gc_tick, [&](BufferId id) {
            const Buffer& b = slot_buffers[id];
            const u64 age = gc_tick - b.trace_lru_tick;
            const unsigned bucket = age < 32 ? 0 : age < 80 ? 1 : age < 160 ? 2 : age < 320 ? 3 : 4;
            sample.age_bytes[bucket] += b.SizeBytes();
            if (age >= sample.age_threshold && !b.is_picked && !b.dma_exposed &&
                !memory_tracker->IsRegionGpuModified(b.CpuAddr(), b.SizeBytes()) &&
                !gpu_modified_ranges.Intersects(b.CpuAddr(), b.SizeBytes()) &&
                !memory_tracker->IsRegionCpuModified(b.CpuAddr(), b.SizeBytes()) &&
                !texture_cache.HasGpuModifiedImageInRegion(b.CpuAddr(), b.SizeBytes())) {
                sample.eligible_clean_bytes += b.SizeBytes();
                ++sample.eligible_clean_count;
            }
        });
    }
    SCOPE_EXIT {
        T8TraceEmit(14, sample.submit, sample);
        if (!t8_submit_lock.test_and_set(std::memory_order_acquire)) {
            t8_submit_latest = sample;
            t8_submit_valid = true;
            t8_submit_lock.clear(std::memory_order_release);
        }
    };
#endif
    SCOPE_EXIT {
        ++gc_tick;
    };
    if (instance.CanReportMemoryUsage()) {
        total_used_memory = instance.GetDeviceMemoryUsage();
    }
#ifdef T8_BUFFER_GC_HOST_TEST
    const bool force_test_gc = std::getenv("T8_FORCE_BUFFER_GC") != nullptr;
#else
    constexpr bool force_test_gc = false;
#endif
    if (!lift_gc_preventive_enabled()) return; // SD mode: preserve dry sampling, skip victims
    if (!force_test_gc && total_used_memory < trigger_gc_memory) {
        return;
    }
    ++selected;
}
int main(int argc,char **argv){
 assert(argc==4);const int enabled=atoi(argv[2]),source=atoi(argv[3]);LiftGcMode before{};lift_gc_mode_snapshot(&before);assert(before.enabled==1&&!before.initialized);
 lift_gc_mode_init(argv[1]);LiftGcMode mode{};lift_gc_mode_snapshot(&mode);assert(mode.enabled==enabled&&mode.source==source&&mode.initialized);
 // Second init cannot change the process mode.
 lift_gc_mode_init(nullptr);assert(lift_gc_preventive_enabled()==enabled);
 BufferCache cache;cache.RunGarbageCollector();LiftGcSubmitSample sample{};
 assert(cache.gc_tick==1&&publications==1&&lift_vc_gc_submit_snapshot(&sample)==1);
 assert(sample.submit==0&&sample.age_bytes[0]==65536&&sample.eligible_clean_bytes==65536);
 if(cache.selected!=unsigned(enabled))return 77;
 printf("GC_SD_MODE_PASS enabled=%d source=%d selected=%u submit=%llu dry_bytes=%llu\n",mode.enabled,mode.source,cache.selected,(unsigned long long)sample.submit,(unsigned long long)sample.age_bytes[0]);
}
