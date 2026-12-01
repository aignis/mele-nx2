#include "telemetry-contract.h"
#include <stdio.h>
#include <string.h>
extern void lift_overlay_log(const char *,...);
static unsigned choice, frozen;
static Me1CachedTelemetry prev;
static int valid;
static char line[256]="Cached OFF effective UNKNOWN U UNKNOWN D UNKNOWN XXH3 UNKNOWN MiB/frame";
int me1_cached_ui_select(unsigned v){if(frozen||v>1)return 0;choice=v;return 1;}
void me1_cached_ui_choice_line(char *out,size_t n){snprintf(out,n,"Upload cached < %s >%s",choice?"ON":"OFF",frozen?" frozen":"");}
int me1_cached_ui_freeze(void){
 if(frozen)return 1;
 if(!me1_cached_configure(choice))return 0;
 frozen=1;valid=0;
 lift_overlay_log("CACHED_CONFIG requested=%u frozen=1",choice);return 1;
}
void me1_cached_ui_window(void){
 Me1CachedTelemetry t;
 if(!me1_cached_snapshot(&t)||t.abi!=ME1_CACHED_ABI){valid=0;snprintf(line,sizeof line,"Cached %s effective UNKNOWN U UNKNOWN D UNKNOWN XXH3 UNKNOWN MiB/frame",choice?"ON":"OFF");return;}
 char u[48],d[48],rate[48];
 if(t.upload_type==ME1_CACHED_UNKNOWN)snprintf(u,sizeof u,"UNKNOWN");else snprintf(u,sizeof u,"%u/0x%x",t.upload_type,t.upload_flags);
 if(t.download_type==ME1_CACHED_UNKNOWN)snprintf(d,sizeof d,"UNKNOWN");else snprintf(d,sizeof d,"%u/0x%x",t.download_type,t.download_flags);
 if(valid&&t.frames>prev.frames&&t.xxh3_bytes>=prev.xxh3_bytes)snprintf(rate,sizeof rate,"%.3f",(double)(t.xxh3_bytes-prev.xxh3_bytes)/(double)(t.frames-prev.frames)/1048576.0);
 else snprintf(rate,sizeof rate,"UNKNOWN");
 snprintf(line,sizeof line,"Cached %s effective %s%s U %s D %s XXH3 %s MiB/frame",t.requested?"ON":"OFF",t.effective?"ON":"OFF",t.fallback?" fallback":"",u,d,rate);
 lift_overlay_log("CACHED_WINDOW requested=%u effective=%u fallback=%u upload=%s download=%s xxh3_bytes=%llu frames=%llu delta_bytes=%llu delta_frames=%llu valid=%d",t.requested,t.effective,t.fallback,u,d,(unsigned long long)t.xxh3_bytes,(unsigned long long)t.frames,(unsigned long long)(valid&&t.xxh3_bytes>=prev.xxh3_bytes?t.xxh3_bytes-prev.xxh3_bytes:0),(unsigned long long)(valid&&t.frames>=prev.frames?t.frames-prev.frames:0),valid&&t.frames>prev.frames&&t.xxh3_bytes>=prev.xxh3_bytes);
 prev=t;valid=1;
}
void me1_cached_ui_line(char *out,size_t n){snprintf(out,n,"%s",line);}

#ifdef __SWITCH__
#include <switch.h>
/* Called by existing selector before any renderer initialization. */
int me1_cached_ui_boot_selector(void *state){
 PadState *pad=(PadState *)state;
 consoleInit(NULL);
 while(appletMainLoop()){
  padUpdate(pad);u64 down=padGetButtonsDown(pad);
  if(down&(HidNpadButton_Left|HidNpadButton_Right))me1_cached_ui_select(!choice);
  char text[96];me1_cached_ui_choice_line(text,sizeof text);
  printf("\x1b[2J\x1b[H%s\nIzquierda/derecha: elegir. A: confirmar.\n",text);consoleUpdate(NULL);
  if(down&HidNpadButton_A){
   if(!me1_cached_ui_freeze()){printf("ERROR: cached configure rejected\n");consoleUpdate(NULL);continue;}
   while(appletMainLoop()){padUpdate(pad);if(!padGetButtons(pad))break;svcSleepThread(16666667);}
   consoleExit(NULL);return 1;
  }
  svcSleepThread(16666667);
 }
 consoleExit(NULL);return 0;
}
#endif
