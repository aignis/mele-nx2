// SPDX-License-Identifier: MIT
#include "lift_overlay.h"
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#ifdef __SWITCH__
#include <switch.h>
#endif
extern unsigned lift_overlay_diagnostic_count(void) __attribute__((weak));
extern void lift_overlay_diagnostic_action(unsigned index,int delta) __attribute__((weak));
extern void lift_overlay_diagnostic_line(unsigned index,char *dst,size_t size) __attribute__((weak));
void lift_overlay_init(LiftOverlay *s) { memset(s,0,sizeof(*s)); s->config.hud=1; s->config.fps=60; }
uint32_t lift_overlay_input(LiftOverlay *s,uint32_t b,uint64_t now) {
 const uint32_t chord=OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS, nav=OVERLAY_UP|OVERLAY_DOWN|OVERLAY_LEFT|OVERLAY_RIGHT|OVERLAY_A|OVERLAY_B;
 uint32_t down=b & ~(uint32_t)s->previous; s->previous=b;
 if ((b&chord)==chord) { if (!s->chord_armed) { s->chord_start=now; s->chord_armed=1; } else if(s->chord_armed==1 && now>=s->chord_start && now-s->chord_start>=1000000000ull) { s->open=!s->open; s->chord_armed=2; } } else s->chord_armed=0;
 if(s->open) {
  unsigned count=4+(lift_overlay_diagnostic_count?lift_overlay_diagnostic_count():0); if(count>32)count=32; if(s->selected>=count)s->selected=0;
  if(down&OVERLAY_B) s->open=0;
  else {
   if(down&OVERLAY_UP) s->selected=(s->selected+count-1)%count;
   if(down&OVERLAY_DOWN) s->selected=(s->selected+1)%count;
   if(down&(OVERLAY_LEFT|OVERLAY_RIGHT)) {
    int d=(down&OVERLAY_LEFT)?-1:1;
    if(s->selected==0) s->config.hud=(s->config.hud+3+d)%3;
    else if(s->selected==1) s->config.apm=(s->config.apm+3+d)%3;
    else if(s->selected==2) { int fps=(int)s->config.fps+d*10; if(fps<30)fps=60; if(fps>60)fps=30; s->config.fps=(unsigned)fps; s->next_frame=0; }
    else if(s->selected>=4 && s->selected!=9 && lift_overlay_diagnostic_action) lift_overlay_diagnostic_action(s->selected-4,d);
   }
   if(down&OVERLAY_A) { if(s->selected==3) s->marker++; else if(s->selected==9 && lift_overlay_diagnostic_action) lift_overlay_diagnostic_action(5,1); }
  }
  return b & ~nav;
 } return b;
}
void lift_overlay_frame(LiftOverlay *s,uint64_t ns) { if(!ns)return; s->frame_ns[s->cursor]=ns; s->cursor=(s->cursor+1)%120; if(s->count<120)s->count++; }
uint64_t lift_overlay_low_ns(const LiftOverlay *s) { uint64_t v[120]; if(!s->count)return 0; memcpy(v,s->frame_ns,s->count*sizeof(*v)); for(unsigned i=1;i<s->count;i++){ uint64_t x=v[i]; unsigned j=i; while(j && v[j-1]<x){v[j]=v[j-1];j--;} v[j]=x; } return v[(s->count-1)/100]; }
uint64_t lift_overlay_pace(LiftOverlay *s,uint64_t now) { uint64_t period=1000000000ull/s->config.fps; if(!s->next_frame || now>s->next_frame+period) s->next_frame=now; uint64_t wait=s->next_frame>now?s->next_frame-now:0; s->next_frame+=period; return wait; }
int lift_overlay_auto_boost(const LiftOverlay *s,uint64_t now) { return s->io_last && now>=s->io_last && now-s->io_last<1000000000ull; }
int lift_overlay_apm_want(unsigned mode,int recent_io) { (void)recent_io; return mode==1; }
int lift_overlay_parse(LiftOverlayConfig *c,const char *text) { unsigned h,a,f; char extra; if(sscanf(text,"hud=%u\napm=%u\nfps=%u %c",&h,&a,&f,&extra)!=3 || h>2 || a>2 || (f!=30 && f!=40 && f!=50 && f!=60)) return 0; *c=(LiftOverlayConfig){h,a,f}; return 1; }
int lift_overlay_format(const LiftOverlayConfig *c,char *dst,size_t n) { return snprintf(dst,n,"hud=%u\napm=%u\nfps=%u\n",c->hud,c->apm,c->fps); }

int lift_overlay_save(const LiftOverlayConfig *c,const char *path) {
 char tmp[512],buf[96]; int plen=snprintf(tmp,sizeof(tmp),"%s.tmp",path), n=lift_overlay_format(c,buf,sizeof(buf));
 if(plen<0 || (size_t)plen>=sizeof(tmp) || n<0 || (size_t)n>=sizeof(buf))return 0;
 FILE *f=fopen(tmp,"w"); if(!f)return 0;
 int ok=fwrite(buf,1,(size_t)n,f)==(size_t)n && fflush(f)==0 && fsync(fileno(f))==0;
 if(fclose(f)!=0)ok=0;
 if(ok)ok=rename(tmp,path)==0;
#ifdef __SWITCH__
 if(ok) (void)fsdevCommitDevice("sdmc");
#endif
 if(!ok) (void)remove(tmp);
 return ok;
}
int lift_overlay_load(LiftOverlayConfig *c,const char *path) {
 FILE *f=fopen(path,"r"); if(!f)return 0; char b[128]; size_t n=fread(b,1,sizeof(b)-1,f); int ok=!ferror(f) && feof(f); fclose(f); b[n]=0;
 return ok && lift_overlay_parse(c,b);
}
int lift_overlay_format_mark(char *dst,size_t n,unsigned marker,uint64_t timestamp) { return snprintf(dst,n,"OVERLAY MARK tramo=%u ts=%llu",marker,(unsigned long long)timestamp); }
#ifdef __SWITCH__
#include <switch.h>
#include <stdarg.h>
#include "lift_session.h"
#include <time.h>
#include <unistd.h>
static FILE *g_overlay_log;
void lift_overlay_log(const char *fmt, ...) {
 char text[512]; va_list ap; va_start(ap,fmt); int n=vsnprintf(text,sizeof(text),fmt,ap); va_end(ap); if(n<0)return;
 printf("%s\n",text); fflush(stdout);
 lift_session_log_line(text);
 if(g_overlay_log) { fprintf(g_overlay_log,"%s\n",text); fflush(g_overlay_log); fsync(fileno(g_overlay_log)); }
}
static LiftOverlay g_ui;
static LiftOverlay g_present;
static unsigned g_hud=1, g_apm, g_fps=60, g_open, g_selected, g_marker, g_revision;
static unsigned g_apm_rc, g_apm_active=3;
static uint64_t g_io_bytes, g_last_frame, g_low, g_frame;
static unsigned g_present_lock;
static int g_battery=-1, g_temp=-100000, g_docked=-1;
extern unsigned lift_overlay_shader_count(void) __attribute__((weak));
static uint64_t runtime_now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return (uint64_t)t.tv_sec*1000000000ull+(uint64_t)t.tv_nsec; }
void lift_overlay_runtime_init(void) {
 lift_overlay_init(&g_ui); lift_overlay_init(&g_present);
 char path[512]; if(lift_session_path(path,sizeof(path),"overlay.log")) g_overlay_log=fopen(path,"a");
 LiftOverlayConfig c; if(lift_overlay_load(&c,"sdmc:/me1/overlay.cfg")) g_ui.config=c;
 g_ui.config.apm=0;
 __atomic_store_n(&g_hud,g_ui.config.hud,__ATOMIC_RELEASE); __atomic_store_n(&g_apm,g_ui.config.apm,__ATOMIC_RELEASE); __atomic_store_n(&g_fps,g_ui.config.fps,__ATOMIC_RELEASE);
}
uint32_t lift_overlay_runtime_input(uint32_t b,uint64_t now) {
 LiftOverlayConfig old=g_ui.config; unsigned marker=g_ui.marker, selected=g_ui.selected, was_open=g_ui.open; uint32_t down=b & ~(uint32_t)g_ui.previous;
 uint32_t out=lift_overlay_input(&g_ui,b,now);
 if(was_open!=g_ui.open || (g_ui.open && (down&(OVERLAY_UP|OVERLAY_DOWN|OVERLAY_LEFT|OVERLAY_RIGHT|OVERLAY_A|OVERLAY_B)))) __atomic_fetch_add(&g_revision,1,__ATOMIC_RELEASE);
 __atomic_store_n(&g_open,g_ui.open,__ATOMIC_RELEASE); __atomic_store_n(&g_selected,g_ui.selected,__ATOMIC_RELEASE); __atomic_store_n(&g_marker,g_ui.marker,__ATOMIC_RELEASE);
 if(memcmp(&old,&g_ui.config,sizeof(old))) {
  __atomic_store_n(&g_hud,g_ui.config.hud,__ATOMIC_RELEASE); __atomic_store_n(&g_apm,g_ui.config.apm,__ATOMIC_RELEASE); __atomic_store_n(&g_fps,g_ui.config.fps,__ATOMIC_RELEASE);
  lift_overlay_log("OVERLAY CHANGE ts=%llu hud=%u apm=%u fps=%u",(unsigned long long)now,g_ui.config.hud,g_ui.config.apm,g_ui.config.fps); (void)lift_overlay_save(&g_ui.config,"sdmc:/me1/overlay.cfg");
 }
 if(was_open && selected>=4 && (down&(OVERLAY_LEFT|OVERLAY_RIGHT|OVERLAY_A))) { lift_overlay_log("OVERLAY DIAGNOSTIC ts=%llu index=%u",(unsigned long long)now,selected-4); }
 if(marker!=g_ui.marker) { char msg[96]; lift_overlay_format_mark(msg,sizeof(msg),g_ui.marker,now); lift_overlay_log("%s",msg); }
 return out;
}
void lift_overlay_note_disk_read(size_t bytes) { if(bytes) __atomic_fetch_add(&g_io_bytes,bytes,__ATOMIC_RELAXED); }
uint64_t lift_overlay_disk_read_bytes(void) { return __atomic_load_n(&g_io_bytes,__ATOMIC_RELAXED); }
unsigned lift_overlay_selected_row(void) { return __atomic_load_n(&g_open,__ATOMIC_ACQUIRE) ? __atomic_load_n(&g_selected,__ATOMIC_RELAXED) : (unsigned)-1; }
unsigned lift_overlay_revision(void) { return __atomic_load_n(&g_revision,__ATOMIC_ACQUIRE); }
unsigned lift_overlay_hud_mode(void) { return __atomic_load_n(&g_hud,__ATOMIC_ACQUIRE); }
unsigned lift_overlay_apm_mode(void) { return __atomic_load_n(&g_apm,__ATOMIC_ACQUIRE); }
void lift_overlay_set_apm_result(int active,unsigned rc) { __atomic_store_n(&g_apm_active,(unsigned)active,__ATOMIC_RELAXED); __atomic_store_n(&g_apm_rc,rc,__ATOMIC_RELEASE); }
void lift_overlay_present(uint64_t now) {
 unsigned fps=__atomic_load_n(&g_fps,__ATOMIC_ACQUIRE); if(g_present.config.fps!=fps) {g_present.config.fps=fps;g_present.next_frame=0;}
 uint64_t wait=lift_overlay_pace(&g_present,now); if(wait) svcSleepThread((s64)wait);
 now=runtime_now(); if(g_last_frame && now>g_last_frame) { lift_overlay_frame(&g_present,now-g_last_frame); __atomic_store_n(&g_frame,now-g_last_frame,__ATOMIC_RELAXED); } g_last_frame=now;
 __atomic_store_n(&g_low,g_present.count>=100 ? lift_overlay_low_ns(&g_present) : 0,__ATOMIC_RELAXED);
    __atomic_store_n(&g_present_lock,0,__ATOMIC_RELEASE);
}
void lift_overlay_get_hud_lines(char *dst,size_t n) {
 if(!dst||!n)return;
 uint64_t low=__atomic_load_n(&g_low,__ATOMIC_RELAXED); unsigned shaders=lift_overlay_shader_count?lift_overlay_shader_count():0;
 unsigned mode=lift_overlay_hud_mode(),open=__atomic_load_n(&g_open,__ATOMIC_ACQUIRE);
 if(!mode && !open) { *dst=0; return; }
 unsigned fps=__atomic_load_n(&g_fps,__ATOMIC_RELAXED), apm=lift_overlay_apm_mode(),rc=__atomic_load_n(&g_apm_rc,__ATOMIC_ACQUIRE),active=__atomic_load_n(&g_apm_active,__ATOMIC_RELAXED);
 char bat[24],temp[24]; int b=__atomic_load_n(&g_battery,__ATOMIC_RELAXED),t=__atomic_load_n(&g_temp,__ATOMIC_RELAXED),dock=__atomic_load_n(&g_docked,__ATOMIC_RELAXED);
 if(b<0) snprintf(bat,sizeof(bat),"--"); else snprintf(bat,sizeof(bat),"%d%%",b);
 if(t==-100000) snprintf(temp,sizeof(temp),"--"); else snprintf(temp,sizeof(temp),"%dC",t/1000);
 uint64_t frame=__atomic_load_n(&g_frame,__ATOMIC_RELAXED);
 snprintf(dst,n,"FPS %.1f %.1fms 1%%LOW %.1f SHADERS(%u)\n%s%s%s%s%s",frame?1000000000.0/(double)frame:0.0,(double)frame/1000000.0,low?1000000000.0/(double)low:0.0,shaders,mode==2?(dock<0?"MODE -- ":dock?"DOCK ":"PORTABLE "):"",mode==2?"APM ":"",mode==2?(active==3?"-- ":active==2?"FASTLOAD ":active==1?"TYPE2 ":"NORMAL "):"",mode==2?bat:"",mode==2?temp:"");
 if(mode==2) { size_t used=strlen(dst); if(used<n) snprintf(dst+used,n-used," rc=%08x",rc); }
 { extern void lift_perf_clock_format(char *,size_t); char clocks[160]; unsigned cpu=0,gpu=0,emc=0,clkrc=0; lift_perf_clock_format(clocks,sizeof clocks); (void)sscanf(clocks,"clk_cpu_mhz=%u clk_gpu_mhz=%u clk_emc_mhz=%u clk_rc=0x%x",&cpu,&gpu,&emc,&clkrc); size_t used=strlen(dst); if(used<n)snprintf(dst+used,n-used,"\nCPU %u GPU %u EMC %u MHZ RC %08X",cpu,gpu,emc,clkrc); }
 if(open) {
  unsigned sel=__atomic_load_n(&g_selected,__ATOMIC_RELAXED); char rows[4][96];
  snprintf(rows[0],sizeof rows[0],"HUD %s",mode==0?"OCULTO":mode==1?"MINIMO":"COMPLETO");
  snprintf(rows[1],sizeof rows[1],"APM %s",apm==0?"NORMAL":apm==1?"TYPE2":"FASTLOAD");
  snprintf(rows[2],sizeof rows[2],"LIMITE %u FPS",fps); snprintf(rows[3],sizeof rows[3],"MARCAR TRAMO");
  size_t used=strlen(dst); if(used<n)snprintf(dst+used,n-used,"\nMENU ");
  for(unsigned i=0;i<4;i++){used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\n%c %s",sel==i?'>':' ',rows[i]);}
  used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\n--- NIVEL 2 ---");
  unsigned count=lift_overlay_diagnostic_count?lift_overlay_diagnostic_count():0;
  for(unsigned i=0;i<count;i++){char row[128]={0}; if(lift_overlay_diagnostic_line)lift_overlay_diagnostic_line(i,row,sizeof row); used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\n%c %s",sel==i+4?'>':' ',row);}
 }
}
void lift_overlay_sample_system(void) {
 static uint64_t last; uint64_t now=runtime_now(); if(last && now-last<1000000000ull)return;last=now;
 int dock=appletGetOperationMode()==AppletOperationMode_Console; __atomic_store_n(&g_docked,dock,__ATOMIC_RELAXED);
 __atomic_store_n(&g_battery,-1,__ATOMIC_RELAXED); __atomic_store_n(&g_temp,-100000,__ATOMIC_RELAXED);
 u32 bat; if(R_SUCCEEDED(psmInitialize())) { if(R_SUCCEEDED(psmGetBatteryChargePercentage(&bat))) __atomic_store_n(&g_battery,(int)bat,__ATOMIC_RELAXED); else __atomic_store_n(&g_battery,-1,__ATOMIC_RELAXED); psmExit(); }
 s32 temp; if(R_SUCCEEDED(tsInitialize())) { if(R_SUCCEEDED(tsGetTemperatureMilliC(TsLocation_Internal,&temp))) __atomic_store_n(&g_temp,temp,__ATOMIC_RELAXED); else __atomic_store_n(&g_temp,-100000,__ATOMIC_RELAXED); tsExit(); }
}
#endif
