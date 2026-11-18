#include <switch.h>
#include <stdint.h>
#include <stdio.h>
#include <unistd.h>
#include "lift_table_meta.h"
#include "lift_table.c"
extern int _fn_0xb3ded0(void);
static FILE *g_log;
static bool g_console_ready;
static void lift_mark(const char *mark) {
    if (g_log) { fputs(mark, g_log); fputc('\n', g_log); fflush(g_log); fsync(fileno(g_log)); }
    if (g_console_ready) { printf("%s\n", mark); consoleUpdate(NULL); }
}
void userAppInit(void) { lift_mark("LIFT_APPINIT_OK"); }
int main(void) {
    PadState pad;
    unsigned i;
    bool found = false;
    lift_mark("LIFT_MAIN");
    smInitialize(); lift_mark("LIFT_SM_OK");
    if (R_FAILED(nxlinkStdio())) lift_mark("LIFT_NXLINK_FAIL"); else lift_mark("LIFT_NXLINK_OK");
    consoleInit(NULL); g_console_ready = true; lift_mark("LIFT_CONSOLE_OK");
    padConfigureInput(8, HidNpadStyleSet_NpadStandard); padInitializeAny(&pad); lift_mark("LIFT_PAD_OK");
    if (R_FAILED(fsdevMountSdmc())) lift_mark("LIFT_FS_FAIL");
    else { g_log = fopen("sdmc:/runtime-lift.log", "wb"); lift_mark("LIFT_FS_OK"); }
    lift_mark("LIFT_LINK_OK entries=" LIFT_TABLE_ENTRIES_TEXT);
    lift_mark("LIFT_READY");
    for (i = 0; i < lift_table_n; ++i) if (lift_table[i].guest_addr == 0xb3ded0u) { found = true; break; }
    if (found) { char mark[128]; snprintf(mark, sizeof(mark), "LIFT_BLOCK_ISOLATED guest=0xb3ded0 entry=%p", (void *)&_fn_0xb3ded0); lift_mark(mark); } else lift_mark("LIFT_BLOCK_FAIL table_address");
    lift_mark("LIFT_BLOCK_NOT_EXECUTED"); lift_mark("LIFT_FRAME_OK"); lift_mark("LIFT_DONE");
    if (g_log) fclose(g_log);
    for (i = 0; i < 60 * 60; ++i) { padUpdate(&pad); if (padGetButtonsDown(&pad) & HidNpadButton_Plus) break; consoleUpdate(NULL); svcSleepThread(1000000000LL / 60); }
    consoleExit(NULL); return 0;
}
