#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#define ME1_HOST_ROOT "/compiled-default/"
#include "path-body.h"

int main(void) {
 char b[1024];
 unsetenv("ME1_GAME_ROOT"); assert(!strcmp(sh_hostpath("/app0/BIOGame\\CookedOrbis/a.bin",b,sizeof b),"/compiled-default/BIOGame/CookedOrbis/a.bin"));
 setenv("ME1_GAME_ROOT","",1); assert(!strcmp(sh_hostpath("/app0/a.bin",b,sizeof b),"/compiled-default/a.bin"));
 setenv("ME1_GAME_ROOT","/alternate root",1); assert(!strcmp(sh_hostpath("/app0/BIOGame\\CookedOrbis/a.bin",b,sizeof b),"/alternate root/BIOGame/CookedOrbis/a.bin"));
 setenv("ME1_GAME_ROOT","/alternate root/",1); assert(!strcmp(sh_hostpath("a.bin",b,sizeof b),"/alternate root/a.bin"));
 setenv("ME1_GAME_ROOT","/",1); assert(!strcmp(sh_hostpath("/app0/a.bin",b,sizeof b),"/a.bin"));
 puts("PASS unset/empty/alternate/space/trailing-slash/root + existing backslash normalization");
}
