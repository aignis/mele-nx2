/* Minimal Switch 2 homebrew (ounce-devkit / libounce): text console + exit on +. */
#include <stdio.h>
#include <switch.h>

int main(int argc, char **argv) {
    (void)argv;
    consoleInit(NULL);
    padConfigureInput(1, HidNpadStyleSet_NpadStandard);
    PadState pad;
    padInitializeDefault(&pad);
    printf("me1-sw2 hello (libounce) argc=%d\nPress + to exit.\n", argc);
    while (appletMainLoop()) {
        padUpdate(&pad);
        if (padGetButtonsDown(&pad) & HidNpadButton_Plus) break;
        consoleUpdate(NULL);
    }
    consoleExit(NULL);
    return 0;
}
