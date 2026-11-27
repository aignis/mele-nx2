// SPDX-License-Identifier: MIT
#include "lift_overlay.h"
#include <stdio.h>
#include <string.h>
void lift_overlay_init(LiftOverlay *s) { memset(s,0,sizeof(*s)); s->config.hud=1; s->config.fps=60; }
uint32_t lift_overlay_input(LiftOverlay *s,uint32_t b,uint64_t now) {
 const uint32_t chord=OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS, nav=OVERLAY_UP|OVERLAY_DOWN|OVERLAY_LEFT|OVERLAY_RIGHT|OVERLAY_A|OVERLAY_B;
 uint32_t down=b & ~(uint32_t)s->previous; s->previous=b;
 if ((b&chord)==chord) { if (!s->chord_armed) { s->chord_start=now; s->chord_armed=1; } else if(s->chord_armed==1 && now>=s->chord_start && now-s->chord_start>=1000000000ull) { s->open=!s->open; s->chord_armed=2; } } else s->chord_armed=0;
 if(s->open) { if(down&OVERLAY_UP) s->selected=(s->selected+3)%4; if(down&OVERLAY_DOWN) s->selected=(s->selected+1)%4; if(down&(OVERLAY_LEFT|OVERLAY_RIGHT|OVERLAY_A)) { int d=(down&OVERLAY_LEFT)?-1:1; if(s->selected==0) s->config.hud=(s->config.hud+3+d)%3; else if(s->selected==1) s->config.apm=(s->config.apm+3+d)%3; else if(s->selected==2) { int fps=(int)s->config.fps+d*10; if(fps<30) fps=60; if(fps>60) fps=30; s->config.fps=(unsigned)fps; s->next_frame=0; } else s->marker++; } return b & ~nav; } return b;
}
void lift_overlay_frame(LiftOverlay *s,uint64_t ns) { if(!ns)return; s->frame_ns[s->cursor]=ns; s->cursor=(s->cursor+1)%120; if(s->count<120)s->count++; }
uint64_t lift_overlay_low_ns(const LiftOverlay *s) { uint64_t v[120]; if(!s->count)return 0; memcpy(v,s->frame_ns,s->count*sizeof(*v)); for(unsigned i=1;i<s->count;i++){ uint64_t x=v[i]; unsigned j=i; while(j && v[j-1]<x){v[j]=v[j-1];j--;} v[j]=x; } return v[(s->count-1)/100]; }
uint64_t lift_overlay_pace(LiftOverlay *s,uint64_t now) { uint64_t period=1000000000ull/s->config.fps; if(!s->next_frame || now>s->next_frame+period) s->next_frame=now; uint64_t wait=s->next_frame>now?s->next_frame-now:0; s->next_frame+=period; return wait; }
int lift_overlay_auto_boost(const LiftOverlay *s,uint64_t now) { return s->io_last && now>=s->io_last && now-s->io_last<1000000000ull; }
int lift_overlay_parse(LiftOverlayConfig *c,const char *text) { unsigned h,a,f; char extra; if(sscanf(text,"hud=%u\napm=%u\nfps=%u %c",&h,&a,&f,&extra)!=3 || h>2 || a>2 || (f!=30 && f!=40 && f!=50 && f!=60)) return 0; *c=(LiftOverlayConfig){h,a,f}; return 1; }
int lift_overlay_format(const LiftOverlayConfig *c,char *dst,size_t n) { return snprintf(dst,n,"hud=%u\napm=%u\nfps=%u\n",c->hud,c->apm,c->fps); }
