#include "lift_diag.h"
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
    if (g_entry_done || !path || !strstr(path, "EntryMenu")) return;
    g_entry_done = 1;
    log_state("entry_before");
    Result rc = appletSetCpuBoostMode(ApmCpuBoostMode_Type2);
    printf("LIFT_PERF appletSetCpuBoostMode(Type2) rc=0x%x (EntryMenu opened, boost_was=%d)\n",
           (unsigned)rc, g_boost_on);
    log_state("entry_after");
    g_boost_on = 0;
}
