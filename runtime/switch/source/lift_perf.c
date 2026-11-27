#include "lift_diag.h"
#include "lift_overlay.h"
/* perf1 + T431/T438: Docked/Boost diagnostics and ApmCpuBoostMode_Type2 profile.
 * Never aborts on APM rejection; logs operation/performance mode and cfg before/after. */
#include <switch.h>
#include <stdio.h>
#include <string.h>

static int g_boost_on;
static int g_entry_done;
static Thread g_apm_thread;

static void log_state(const char *tag) {
    AppletOperationMode op = appletGetOperationMode();
    ApmPerformanceMode app_mode = appletGetPerformanceMode();
    Result rc_init = apmInitialize();
    (void)rc_init;
    ApmPerformanceMode apm_mode = ApmPerformanceMode_Invalid;
    Result rc_m = apmGetPerformanceMode(&apm_mode);
    u32 cfg = 0;
    Result rc_cfg = R_SUCCEEDED(rc_m) ? apmGetPerformanceConfiguration(apm_mode, &cfg) : rc_m;
    printf("LIFT_PERF %s op=%d app_mode=%d apm_mode=%d rc_m=0x%x rc_cfg=0x%x cfg=0x%08x\n",
           tag, (int)op, (int)app_mode, (int)apm_mode,
           (unsigned)rc_m, (unsigned)rc_cfg, (unsigned)cfg);
    fflush(stdout);
}

static void apm_main(void *arg) {
    (void)arg;
#ifdef LIFT_T73_SIX_CORE
    { extern void lift_2c0_bind(const char *,int); lift_2c0_bind("apm",0); }
#endif
    Result rc = apmInitialize();
    printf("LIFT_PERF apmInitialize rc=0x%x\n", (unsigned)rc);
    ApmPerformanceMode mode = ApmPerformanceMode_Invalid;
    rc = apmGetPerformanceMode(&mode);
    printf("LIFT_PERF apmGetPerformanceMode rc=0x%x mode=%d\n", (unsigned)rc, (int)mode);
    if (R_FAILED(rc)) {
        fflush(stdout);
        return;
    }
    u32 orig = 0;
    rc = apmGetPerformanceConfiguration(mode, &orig);
    printf("LIFT_PERF apmGetPerformanceConfiguration rc=0x%x cfg=0x%08x\n", (unsigned)rc, (unsigned)orig);
    u32 want_cfg = (mode == ApmPerformanceMode_Boost) ? 0x9222000Bu : 0x9222000Cu;
    rc = apmSetPerformanceConfiguration(mode, want_cfg);
    printf("LIFT_PERF apmSetPerformanceConfiguration(mode=%d,cfg=0x%08x) rc=0x%x\n",
           (int)mode, (unsigned)want_cfg, (unsigned)rc);
    log_state("apm_after");
    fflush(stdout);
}

void lift_perf_boost_start(void) {
    Result rc = appletInitialize();
    printf("LIFT_PERF appletInitialize rc=0x%x\n", (unsigned)rc);
    log_state("start_before");
    rc = appletSetCpuBoostMode(ApmCpuBoostMode_FastLoad);
    printf("LIFT_PERF appletSetCpuBoostMode(FastLoad) rc=0x%x\n", (unsigned)rc);
    g_boost_on = R_SUCCEEDED(rc);
    log_state("start_after");
    Result tr = threadCreate(&g_apm_thread, apm_main, NULL, NULL, 0x10000, 0x3B, -2);
    if (R_SUCCEEDED(tr)) tr = threadStart(&g_apm_thread);
    printf("LIFT_PERF apm thread rc=0x%x\n", (unsigned)tr);
    fflush(stdout);
}

/* called for every guest file open: EntryMenu = the load is over */
void lift_perf_note_open(const char *path) {
    if (!path || !strstr(path,"EntryMenu") || g_entry_done) return;
    g_entry_done=1;
}

void lift_perf_overlay_tick(void) {
    static uint64_t previous_bytes, last_io, last_check;
    static int attempted=-1, active=-1;
    uint64_t now=armTicksToNs(armGetSystemTick());
    if(last_check && now-last_check<100000000ull) return;
    last_check=now;
    uint64_t bytes=lift_overlay_disk_read_bytes(); if(bytes!=previous_bytes) {last_io=now; previous_bytes=bytes;}
    unsigned mode=lift_overlay_apm_mode();
    int want=lift_overlay_apm_want(mode,last_io && now-last_io<1000000000ull);
    if(want==attempted) return;
    Result rc=appletSetCpuBoostMode(want?ApmCpuBoostMode_Type2:ApmCpuBoostMode_Normal);
    if(R_SUCCEEDED(rc)) active=want;
    lift_overlay_set_apm_result(active<0?2:active,(unsigned)rc);
    lift_overlay_log("OVERLAY APM ts=%llu requested=%d rc=0x%x",(unsigned long long)now,want,(unsigned)rc);
    attempted=want;
}
