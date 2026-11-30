#include "lift_overlay.h"
#include <assert.h>
#include <string.h>
#include <stdio.h>
int main(void){LiftOverlay u;lift_overlay_init(&u);assert(!u.config.cpu_metrics);LiftOverlayConfig c;assert(lift_overlay_parse(&c,"hud=1\napm=0\nfps=60\nrefresh_ms=1000\nresolution=0\n"));assert(!c.cpu_metrics);u.open=u.submenu=1;u.selected=11;lift_overlay_input(&u,OVERLAY_RIGHT,10);assert(u.config.cpu_metrics==1 && u.config.hud==1);char b[256];lift_overlay_format(&u.config,b,sizeof b);assert(lift_overlay_parse(&c,b) && c.cpu_metrics==1);assert(!lift_overlay_parse(&c,"hud=1\napm=0\nfps=60\nresolution=0\ncpu_metrics=2\n"));u.submenu=0;u.selected=5;u.previous=0;lift_overlay_input(&u,OVERLAY_A,20);assert(!u.config.cpu_metrics);puts("PASS independent menu default OFF reset config legacy roundtrip invalid");}
