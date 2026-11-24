/* SPDX-License-Identifier: MIT */
#include "lift_session.h"
#include "lift_2c0.h"
#include "lift_vc_profile.h"
#include "lift_memory_metrics.h"
#include "lift_vma_json.h"
#include "lift_gc_submit.h"
#include "lift_gc_mode.h"
#include <stddef.h>
_Static_assert(sizeof(LiftGcSubmitSample)==192,"GC submit ABI v1 size");
_Static_assert(offsetof(LiftGcSubmitSample,dma_marked_bytes)==184,"GC submit ABI v1 layout");
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#ifdef __SWITCH__
#include <switch.h>
static uint64_t profile_now_ns(void) { return armTicksToNs(armGetSystemTick()); }
#else
#include <time.h>
static uint64_t profile_now_ns(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return (uint64_t)t.tv_sec*1000000000u+(uint64_t)t.tv_nsec; }
#endif
static uint64_t tick_ms(void) { return profile_now_ns()/1000000u; }
static int append(char *out,size_t cap,size_t *used,const char *fmt,...) {
    va_list ap; va_start(ap,fmt); int n=vsnprintf(out+*used,cap-*used,fmt,ap); va_end(ap);
    if(n<0 || (size_t)n>=cap-*used) return 0;
    *used+=(size_t)n;
    return 1;
}
static int roles(char *out,size_t cap,size_t *used,const Lift2c0Snapshot *a) {
    static const char *names[]={"guest","cp","pending_ops","audio"};
    if(!append(out,cap,used," affinity_generation=%llu",(unsigned long long)a->generation))return 0;
    for(unsigned i=0;i<LIFT_2C0_ROLES;i++) {
        const Lift2c0Record *r=&a->roles[i];
        if(!append(out,cap,used," %s_valid=%u %s_updates=%llu %s_process=%llx %s_chosen=%llx %s_before=%llx %s_after=%llx %s_core=%d %s_ideal=%d %s_priority=%d %s_rc=%x,%x,%x,%x,%x",names[i],r->valid,names[i],(unsigned long long)r->updates,names[i],(unsigned long long)r->process,names[i],(unsigned long long)r->chosen,names[i],(unsigned long long)r->before,names[i],(unsigned long long)r->after,names[i],r->core_now,names[i],r->ideal,names[i],r->priority,names[i],r->info_rc,r->before_rc,r->priority_rc,r->set_rc,r->after_rc))return 0;
    }
    return 1;
}
static int memory_metrics(char *out,size_t cap,size_t *used) {
    LiftVcMemorySample m={0};int valid=lift_vc_memory_snapshot(&m);
    static uint64_t previous_id,previous_context;
    uint64_t skipped=valid==1?((m.context_id!=previous_context)?(m.sample_id?m.sample_id-1:0):(m.sample_id>previous_id?m.sample_id-previous_id-1:0)):0;
    int repeated=valid==1&&m.context_id==previous_context&&m.sample_id==previous_id;
    int reset=valid==1&&previous_context!=0&&m.context_id!=previous_context;
    if(!append(out,cap,used," MEMORY valid=%d sample=%llu gpu_submit=%llu context=%llu tick_ns=%llu collect_ns=%llu total_collect_ns=%llu max_collect_ns=%llu publication_drops=%llu collect_failures=%llu skipped=%llu repeated=%d reset=%d selection_available=%u vk_device_memory_vma_owned=%llu vma_allocation_objects=%llu max_vk_allocations=%llu block_bytes=%llu allocation_bytes=%llu heaps=%u",valid,(unsigned long long)m.sample_id,(unsigned long long)m.gpu_submit_id,(unsigned long long)m.context_id,(unsigned long long)m.tick_ns,(unsigned long long)m.collection_ns,(unsigned long long)m.collection_total_ns,(unsigned long long)m.collection_max_ns,(unsigned long long)m.publication_drops,(unsigned long long)m.collection_failures,(unsigned long long)skipped,repeated,reset,m.selection_counters_available,(unsigned long long)m.vk_device_memory_count_vma_owned,(unsigned long long)m.vma_allocation_count,(unsigned long long)m.max_memory_allocation_count,(unsigned long long)m.block_bytes,(unsigned long long)m.allocation_bytes,m.heap_count))return 0;
    if(valid==1)for(unsigned i=0;i<m.heap_count&&i<LIFT_MEMORY_MAX_HEAPS;i++) {
        const LiftVcMemoryHeap *h=&m.heaps[i];
        if(!append(out,cap,used," h%u_size=%llu h%u_flags=%llu h%u_vk_memory=%llu h%u_vma_objects=%llu h%u_block_bytes=%llu h%u_alloc_bytes=%llu h%u_free_ranges=%llu h%u_largest_free_range=%llu",i,(unsigned long long)h->size_bytes,i,(unsigned long long)h->flags,i,(unsigned long long)h->vk_device_memory_count,i,(unsigned long long)h->vma_allocation_count,i,(unsigned long long)h->block_bytes,i,(unsigned long long)h->allocation_bytes,i,(unsigned long long)h->unused_range_count,i,(unsigned long long)h->largest_unused_range_bytes))return 0;
    }
    if(valid==1){previous_id=m.sample_id;previous_context=m.context_id;}
    return 1;
}
#include "lift_gc_series.inc"
static int snapshot(char *out,size_t cap,void *unused) {
    (void)unused; LiftVcProfile p={0}; LiftVcProfileError e={0}; LiftVcBridgeProfile b={0}; LiftVcShutdownStatus s={0}; Lift2c0Snapshot a={0};
    if(lift_vc_telemetry_snapshot(&p,&e,&s)==LIFT_PROFILE_BUSY || lift_2c0_try_snapshot(&a)==LIFT_PROFILE_BUSY)return LIFT_PROFILE_BUSY;
    int pv=p.frames!=0,ev=e.count!=0,sv=s.drain_attempted!=0;
    lift_vc_bridge_profile_snapshot(&b);
    size_t n=0;
    if(!append(out,cap,&n,"PROFILE valid=%d frames=%llu F_ns=%llu R_ns=%llu scan_ns=%llu upload_ns=%llu drain_ns=%llu finish_ns=%llu api_fail=%llu api_wait_ns=%llu bytes_hashed=%llu invalidations=%llu gen_skips=%llu scan_unmapped=%llu never_gpu_modified=%llu upload_unscanned=%llu error_valid=%d error_count=%llu operation=%.48s message=%.192s bridge_try_fail=%llu bridge_wait_ns=%llu bridge_errors=%llu shutdown_valid=%d apply_attempted=%u apply_failed=%u drain_attempted=%u drain_completed=%u drain_failed=%u abandoned=%u apply_error=%.192s drain_error=%.192s",pv,(unsigned long long)p.frames,(unsigned long long)p.F_ns,(unsigned long long)p.R_cp_ns,(unsigned long long)p.S_scan_ns,(unsigned long long)p.S_upload_ns,(unsigned long long)p.W_drain_ns,(unsigned long long)p.W_finish_ns,(unsigned long long)p.api_fail,(unsigned long long)p.api_wait_ns,(unsigned long long)p.bytes_hashed,(unsigned long long)p.invalidations,(unsigned long long)p.gen_skips,(unsigned long long)p.scan_unmapped,(unsigned long long)p.never_gpu_modified,(unsigned long long)p.upload_unscanned,ev,(unsigned long long)e.count,e.operation,e.message,(unsigned long long)b.try_fail,(unsigned long long)b.wait_ns,(unsigned long long)b.errors,sv,s.apply_attempted,s.apply_failed,s.drain_attempted,s.drain_completed,s.drain_failed,s.resources_abandoned,s.apply_error,s.drain_error) || !roles(out,cap,&n,&a) || !memory_metrics(out,cap,&n)) return (int)cap;
    LiftVmaJsonStatus j={0};lift_vma_json_snapshot(&j);
    if(!append(out,cap,&n," VMA_JSON owner=%llu attempted=%llu completed=%llu failed=%llu busy=%llu quota_skips=%llu periodic_bytes=%llu oom_bytes=%llu build_ns=%llu io_ns=%llu total_ns=%llu max_total_ns=%llu bytes=%llu errno=%llu status_drops=%llu driver_budget_valid=%llu",(unsigned long long)j.owner_available,(unsigned long long)j.attempted,(unsigned long long)j.completed,(unsigned long long)j.failed,(unsigned long long)j.busy,(unsigned long long)j.quota_skips,(unsigned long long)j.periodic_bytes,(unsigned long long)j.oom_bytes,(unsigned long long)j.last_build_ns,(unsigned long long)j.last_io_ns,(unsigned long long)j.last_total_ns,(unsigned long long)j.max_total_ns,(unsigned long long)j.last_bytes,(unsigned long long)j.last_errno,(unsigned long long)j.status_drops,(unsigned long long)j.driver_budget_valid))return (int)cap;
    LiftGcMode mode;lift_gc_mode_snapshot(&mode);
    if(!append(out,cap,&n," GC_MODE enabled=%d source=%d errno=%d initialized=%d",mode.enabled,mode.source,mode.error,mode.initialized))return (int)cap;
    if(!gc_submit_metrics(out,cap,&n))return (int)cap;
    return (int)n;
}
static void fatal_write(char *payload) {
    char line[2304]; const char *build=lift_session_build(),*run=lift_session_run(); if(!build||!run)return;
    for(char *p=payload;*p;p++)if(*p=='\r'||*p=='\n')*p=' ';
    int n=snprintf(line,sizeof line,"build=%s run=%s tick=%llu %s\n",build,run,(unsigned long long)tick_ms(),payload);
    if(n>0&&(size_t)n<sizeof line)(void)lift_session_append_fatal(line,(unsigned long)n);
}
static void affinity_fatal(const Lift2c0Snapshot *a,void *unused) {
    (void)unused; char data[2048]; size_t n=0;
    if(append(data,sizeof data,&n,"FATAL_AFFINITY")&&roles(data,sizeof data,&n,a))fatal_write(data);
}
static void shutdown_fatal(const LiftVcShutdownStatus *s,void *unused) {
    (void)unused; char data[600]; size_t n=0;
    if(append(data,sizeof data,&n,"FATAL_SHUTDOWN apply_attempted=%u apply_failed=%u drain_attempted=%u drain_completed=%u drain_failed=%u abandoned=%u apply_error=%.192s drain_error=%.192s",s->apply_attempted,s->apply_failed,s->drain_attempted,s->drain_completed,s->drain_failed,s->resources_abandoned,s->apply_error,s->drain_error))fatal_write(data);
}
void lift_profile_integration_register(void) {
    lift_gc_mode_init("sdmc:/me1/gc-preventive.txt");
    LiftGcMode mode;lift_gc_mode_snapshot(&mode);
    const char *build=lift_session_build(),*run=lift_session_run();
    if(build && run) {
        char line[256];int n=snprintf(line,sizeof line,"build=%s run=%s tick=%llu GC_MODE enabled=%d source=%d errno=%d initialized=%d\n",build,run,(unsigned long long)tick_ms(),mode.enabled,mode.source,mode.error,mode.initialized);
        if(n>0 && (size_t)n<sizeof line)(void)lift_session_append_profile(line,(unsigned long)n,0);
    }
    lift_profile_register(snapshot,NULL);
    lift_2c0_set_fatal_sink(affinity_fatal,NULL);
    lift_vc_shutdown_set_fatal_sink(shutdown_fatal,NULL);
}
