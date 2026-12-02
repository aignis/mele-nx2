#include "renderer_overlay.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
int main(void){char b[1024];assert(renderer_overlay_request(0)==-2);assert(renderer_overlay_request(4)==-1);assert(renderer_overlay_toggle()==-2);renderer_overlay_format(b,sizeof b,0);assert(strstr(b,"ABIrc=-2"));assert(strstr(b,"ms/frame=N/D"));assert(strstr(b,"scan_total=N/D"));puts("PASS absent provider fails closed; no invented metrics");}
