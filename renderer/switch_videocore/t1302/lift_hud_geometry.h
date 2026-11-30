#pragma once
#include <stddef.h>
#include <stdint.h>
/* Shared C/C++ producer/renderer contract. All dimensions are physical pixels.
 * rows excludes footer and padding. Producers must reserve header, errors and
 * measured wrapped metric rows before assigning remaining rows to menu items.
 * Wrap BEFORE measuring or scrolling, retaining selection marker on continuations.
 * A false wrap result must be displayed as an explicit error, never clipped.
 */
enum { LIFT_HUD_GLYPH_W=5, LIFT_HUD_GLYPH_H=7, LIFT_HUD_ADVANCE=6,
       LIFT_HUD_LINE_PITCH=9, LIFT_HUD_PAD_X=8, LIFT_HUD_PAD_Y=6,
       LIFT_HUD_MAX_W=1024, LIFT_HUD_MAX_H=2160, LIFT_HUD_MAX_COLS=68,
       LIFT_HUD_TEXT_BYTES=32768 };
typedef struct LiftHudGeometry {
 uint32_t width,height,scale,columns,rows,footer_height;
} LiftHudGeometry;
static inline LiftHudGeometry lift_hud_geometry(uint32_t width,uint32_t height) {
 LiftHudGeometry g={0};
 g.width=(uint32_t)(((uint64_t)width*28)/100);if(g.width>LIFT_HUD_MAX_W)g.width=LIFT_HUD_MAX_W;
 g.height=height>LIFT_HUD_MAX_H?LIFT_HUD_MAX_H:height;g.scale=height>=1000?2:1;
 g.footer_height=7*g.scale+10;
 if(g.width>2*LIFT_HUD_PAD_X)g.columns=(g.width-2*LIFT_HUD_PAD_X)/(LIFT_HUD_ADVANCE*g.scale);
 if(g.columns>LIFT_HUD_MAX_COLS)g.columns=LIFT_HUD_MAX_COLS;
 if(g.height>2*LIFT_HUD_PAD_Y+g.footer_height)
  g.rows=(g.height-2*LIFT_HUD_PAD_Y-g.footer_height+2*g.scale)/(LIFT_HUD_LINE_PITCH*g.scale);
 return g;
}
/* Exact wrapping preserves every source byte except CR. Menu lines beginning
 * with "> " or "  " keep their marker on continuation lines. Returns 0 on
 * insufficient space/columns; destination is reset, so no partial output escapes.
 */
static inline int lift_hud_wrap(char* dst,size_t capacity,const char* src,unsigned columns,unsigned* rows) {
 size_t used=0;unsigned count=0;
 if(rows)*rows=0;
 if(!dst||!capacity||!src||columns<3)return 0;
 dst[0]=0;
 while(*src) {
  const char* end=src;while(*end&&*end!='\n')++end;
  const int marked=end-src>=2&&(src[0]=='>'||src[0]==' ')&&src[1]==' ';
  const char marker=src[0];const char* cur=src+(marked?2:0);
  do {
   if(count){if(used+1>=capacity)goto fail;dst[used++]='\n';}
   if(marked){if(used+2>=capacity)goto fail;dst[used++]=marker;dst[used++]=' ';}
   unsigned col=marked?2:0;
   while(cur<end&&col<columns){char c=*cur++;if(c=='\r')continue;if(used+1>=capacity)goto fail;dst[used++]=c;++col;}
   ++count;
  }while(cur<end);
  src=*end?end+1:end;
  if(*end&&! *src){if(used+1>=capacity)goto fail;dst[used++]='\n';++count;}
 }
 dst[used]=0;if(rows)*rows=count;return 1;
fail:dst[0]=0;if(rows)*rows=0;return 0;
}
