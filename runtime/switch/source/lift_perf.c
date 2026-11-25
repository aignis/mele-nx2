#include "lift_diag.h"
/* perf1: CPU boost during the load, like LostOdysseyRecomp (Jorsall1, GPL-3.0, branch switch2-ouncevk,
 * os/switch/switch_runtime.cpp: SetLoadingBoost -> appletSetCpuBoostMode(FastLoad / Normal); ApmThreadMain ->
 * apmSetPerformanceConfiguration(mode, 0x92220008) from a priority-0x3B thread). The result codes go to the log. */
#include <switch.h>
#include <stdio.h>
#include <string.h>

static int g_boost_on;
static Thread g_apm_thread;

static void apm_main(void *arg) {
    (void)arg;
#ifdef LIFT_T73_SIX_CORE
    { extern void lift_2c0_bind(const char *,int); lift_2c0_bind("apm",0); }
#endif
    Result rc = apmInitialize();
    LIFT_DIAG_PRINTF("LIFT_PERF apmInitialize rc=0x%x\n", (unsigned)rc);
    if (R_FAILED(rc)) return;
    ApmPerformanceMode mode = ApmPerformanceMode_Invalid;
    rc = apmGetPerformanceMode(&mode);
    LIFT_DIAG_PRINTF("LIFT_PERF apmGetPerformanceMode rc=0x%x mode=%d\n", (unsigned)rc, (int)mode);
    if (R_FAILED(rc) || mode != ApmPerformanceMode_Normal) return;
    u32 orig = 0;
    rc = apmGetPerformanceConfiguration(mode, &orig);
    LIFT_DIAG_PRINTF("LIFT_PERF apmGetPerformanceConfiguration rc=0x%x cfg=0x%08x\n", (unsigned)rc, (unsigned)orig);
    rc = apmSetPerformanceConfiguration(mode, 0x92220008);
    LIFT_DIAG_PRINTF("LIFT_PERF apmSetPerformanceConfiguration(0x92220008) rc=0x%x\n", (unsigned)rc);
    fflush(stdout);
}

void lift_perf_boost_start(void) {
    Result rc = appletInitialize();
    LIFT_DIAG_PRINTF("LIFT_PERF appletInitialize rc=0x%x\n", (unsigned)rc);
    rc = appletSetCpuBoostMode(ApmCpuBoostMode_FastLoad);
    LIFT_DIAG_PRINTF("LIFT_PERF appletSetCpuBoostMode(FastLoad) rc=0x%x\n", (unsigned)rc);
    g_boost_on = R_SUCCEEDED(rc);
    if (R_FAILED(rc)) {
        Result tr = threadCreate(&g_apm_thread, apm_main, NULL, NULL, 0x10000, 0x3B, -2);
        if (R_SUCCEEDED(tr)) tr = threadStart(&g_apm_thread);
        LIFT_DIAG_PRINTF("LIFT_PERF apm thread rc=0x%x\n", (unsigned)tr);
    }
    fflush(stdout);
}

/* called for every guest file open: EntryMenu = the load is over */
void lift_perf_note_open(const char *path) {
    if (!g_boost_on || !path || !strstr(path, "EntryMenu")) return;
    Result rc = appletSetCpuBoostMode(ApmCpuBoostMode_Normal);
    LIFT_DIAG_PRINTF("LIFT_PERF appletSetCpuBoostMode(Normal) rc=0x%x (EntryMenu opened)\n", (unsigned)rc);
    g_boost_on = 0;
}
