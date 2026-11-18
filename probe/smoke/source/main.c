#include <switch.h>
#if SMOKE_LEVEL >= 3
#include <stdio.h>
#endif
#if SMOKE_LEVEL >= 2
#include <unistd.h>

static void smoke_mark(const char *mark, unsigned length) {
    (void)write(1, mark, length);
}
#endif

void __appInit(void) {
#if SMOKE_LEVEL >= 1
#if SMOKE_LEVEL >= 2
    smoke_mark("M_SM\n", 5);
#endif
    smInitialize();
#endif
#if SMOKE_LEVEL >= 2
    nxlinkStdio();
    smoke_mark("M_NX\n", 5);
#endif
}

int main(int argc, char **argv) {
    (void)argc;
    (void)argv;

#if SMOKE_LEVEL >= 3
    consoleInit(NULL);
    printf("SMOKE3 OK\n");
    consoleUpdate(NULL);
#endif
#if SMOKE_LEVEL >= 2
    smoke_mark("M_SLEEP\n", 8);
#endif
    svcSleepThread(5000000000ULL);
#if SMOKE_LEVEL >= 2
    smoke_mark("M_DONE\n", 7);
#endif
#if SMOKE_LEVEL >= 3
    consoleExit(NULL);
#endif
    return 0;
}

