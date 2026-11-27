// SPDX-License-Identifier: MIT
// Start the real renderer after main mapped/loaded the arena, before guest entry.
// The existing host main and CPU fault implementation are preserved byte-for-byte.
#include "lift_guest_arena.h"
#include "lift_videocore_bridge.h"
#include <stdio.h>
#include <stdlib.h>
int __real_lift_patch_imports(void);
int __wrap_lift_patch_imports(void) {
 int rc=lift_vc_bridge_start(NULL,1920,1080,guest,LIFT_GUEST_SIZE);
 if(rc){fprintf(stderr,"T590_RENDERER_START rc=%d\n",rc);_Exit(4);}
 lift_vc_bridge_attach(guest,LIFT_GUEST_SIZE);
 fprintf(stderr,"T590_RENDERER_START rc=0 VC_MOCK=0\n");
 return __real_lift_patch_imports();
}
