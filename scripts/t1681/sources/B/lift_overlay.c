#include <stdint.h>
extern int pf_switch_mark(unsigned,uint64_t) __attribute__((weak));
extern const char *pf_switch_status(void) __attribute__((weak));
extern const char *pf_switch_reason(void) __attribute__((weak));
extern const char *pf_switch_mark_result(void) __attribute__((weak));
// SPDX-License-Identifier: MIT
#include "lift_overlay.h"
#include "lift_instrumentation.h"
static uint64_t instrumentation_state;
uint64_t lift_instrumentation_state(void) { return __atomic_load_n(&instrumentation_state,__ATOMIC_ACQUIRE); }
void lift_instrumentation_set(unsigned light) {
 uint64_t old=lift_instrumentation_state(),next;
 do { if((old&1)==!!light)return; next=((old+2)&~UINT64_C(1))|!!light; }
 while(!__atomic_compare_exchange_n(&instrumentation_state,&old,next,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE));
}
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <errno.h>
#ifdef __SWITCH__
#include <switch.h>
#endif
extern void t8_diag_reset(void) __attribute__((weak));
extern unsigned lift_overlay_diagnostic_count(void) __attribute__((weak));
extern void lift_overlay_diagnostic_action(unsigned index,int delta) __attribute__((weak));
extern void lift_overlay_diagnostic_line(unsigned index,char *dst,size_t size) __attribute__((weak));
typedef struct { unsigned id; unsigned navigable; } OverlayMenuRow;
static const OverlayMenuRow kPrincipalRows[]={{0,1},{1,1},{2,1},{3,1},{5,1},{4,1}};
static const OverlayMenuRow kAdvancedRows[]={{0,1},{8,1},{9,1},{1,1},{3,1},{2,1},{7,1},{5,1},{6,1},{10,1},{11,1},{4,0}};
static const OverlayMenuRow *overlay_menu_rows(unsigned submenu,size_t *count) { const OverlayMenuRow *rows=submenu?kAdvancedRows:kPrincipalRows; *count=submenu?(sizeof kAdvancedRows/sizeof *kAdvancedRows):(sizeof kPrincipalRows/sizeof *kPrincipalRows); return rows; }
unsigned lift_overlay_menu_count(unsigned submenu) { return submenu ? (unsigned)(sizeof kAdvancedRows/sizeof *kAdvancedRows) : (unsigned)(sizeof kPrincipalRows/sizeof *kPrincipalRows); }
unsigned lift_overlay_menu_row(unsigned submenu,unsigned position,unsigned *id,unsigned *navigable) { size_t count=0; const OverlayMenuRow *rows=overlay_menu_rows(submenu,&count); if(position>=count)return 0; if(id)*id=rows[position].id; if(navigable)*navigable=rows[position].navigable; return 1; }
static unsigned overlay_menu_move(unsigned submenu,unsigned selected,int direction) {
 size_t count=0; const OverlayMenuRow *rows=overlay_menu_rows(submenu,&count); size_t at=0;
 for(size_t i=0;i<count;i++) if(rows[i].id==selected && rows[i].navigable) {at=i;break;}
 if(selected==4 && submenu) at=direction>0?count-2:0;
 for(size_t step=0;step<count;step++) {at=(direction>0)?(at+1)%count:(at+count-1)%count; if(rows[at].navigable)return rows[at].id;}
 return selected;
}
void lift_overlay_init(LiftOverlay *s) { memset(s,0,sizeof(*s)); s->config.hud=1; s->config.fps=60; s->config.refresh_ms=1000; }
uint32_t lift_overlay_input(LiftOverlay *s,uint32_t b,uint64_t now) {
 unsigned fixed_apm=s->config.apm;
 const uint32_t chord=OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS, nav=OVERLAY_UP|OVERLAY_DOWN|OVERLAY_LEFT|OVERLAY_RIGHT|OVERLAY_A|OVERLAY_B;
 uint32_t down=b & ~(uint32_t)s->previous; s->previous=b;
 if ((b&chord)==chord) { if (!s->chord_armed) { s->chord_start=now; s->chord_armed=1; } else if(s->chord_armed==1 && now>=s->chord_start && now-s->chord_start>=1000000000ull) { s->open=!s->open; s->chord_armed=2; } } else s->chord_armed=0;
 if(s->open) {
  size_t count=0; (void)overlay_menu_rows(s->submenu,&count);
  if(down&OVERLAY_B) { if(s->submenu){s->submenu=0;s->selected=4;} else s->open=0; }
  else {
   unsigned action_selected=s->selected;
   if(down&OVERLAY_UP) s->selected=overlay_menu_move(s->submenu,s->selected,-1);
   if(down&OVERLAY_DOWN) s->selected=overlay_menu_move(s->submenu,s->selected,1);
   if(!s->submenu && action_selected==4 && (down&(OVERLAY_A|OVERLAY_RIGHT))) {s->submenu=1;s->selected=0;}
   else if(down&(OVERLAY_LEFT|OVERLAY_RIGHT)) {
    int d=(down&OVERLAY_LEFT)?-1:1;
    if(s->submenu) {if(s->selected==11)s->config.instrumentation^=1; else if(s->selected==10)s->config.resolution^=1; else if(s->selected==6) { unsigned v=s->config.refresh_ms; s->config.refresh_ms=d>0?(v==500?1000:v==1000?2000:500):(v==2000?1000:v==1000?500:2000); } else if((s->selected<4 || s->selected==8 || s->selected==9) && lift_overlay_diagnostic_action)lift_overlay_diagnostic_action(s->selected,d);}
    else if(s->selected==0) s->config.hud=(s->config.hud+3+d)%3;
    else if(s->selected==1 && !(pf_switch_status && !strcmp(pf_switch_status(),"RUN"))) s->config.apm=(s->config.apm+3+d)%3;
    else if(s->selected==2) { int fps=(int)s->config.fps+d*10; if(fps<30)fps=60; if(fps>60)fps=30; s->config.fps=(unsigned)fps; s->next_frame=0; }
   } else if(down&OVERLAY_A) {
    if(s->submenu && (action_selected==5 || action_selected==7) && lift_overlay_diagnostic_action)lift_overlay_diagnostic_action(s->selected,1);
    else if(!s->submenu && action_selected==3){s->marker++;if(pf_switch_mark)pf_switch_mark(s->marker,now);}
    else if(!s->submenu && action_selected==5){s->config=(LiftOverlayConfig){1,0,60,1000,0,0};s->next_frame=0;if(t8_diag_reset)t8_diag_reset();}
   }
  }
  if(pf_switch_status && !strcmp(pf_switch_status(),"RUN"))s->config.apm=fixed_apm;
  return b & ~nav;
 } return b;
}
void lift_overlay_filter_pad(LiftOverlay *s,uint64_t *buttons,int32_t *lx,int32_t *ly,int32_t *rx,int32_t *ry) {
 /* Keep B/the closing chord out of scePad until physical release. The raw
  * controller still drives the overlay; only the guest snapshot is filtered. */
 if(s->open) s->capture_until_release=1;
 if(s->capture_until_release) {
  if(!s->open && !*buttons) s->capture_until_release=0;
  *buttons=0; *lx=0; *ly=0; *rx=0; *ry=0;
 }
}
void lift_overlay_frame(LiftOverlay *s,uint64_t ns) { if(!ns)return; s->interval_ns+=ns; s->interval_frames++; if(!lift_instrumentation_full())return; s->frame_ns[s->cursor]=ns; s->cursor=(s->cursor+1)%120; if(s->count<120)s->count++; }
uint64_t lift_overlay_low_ns(const LiftOverlay *s) { uint64_t v[120]; if(!s->count)return 0; memcpy(v,s->frame_ns,s->count*sizeof(*v)); for(unsigned i=1;i<s->count;i++){ uint64_t x=v[i]; unsigned j=i; while(j && v[j-1]<x){v[j]=v[j-1];j--;} v[j]=x; } return v[(s->count-1)/100]; }
uint64_t lift_overlay_pace(LiftOverlay *s,uint64_t now) { uint64_t period=1000000000ull/s->config.fps; if(!s->next_frame || now>s->next_frame+period) s->next_frame=now; uint64_t wait=s->next_frame>now?s->next_frame-now:0; s->next_frame+=period; return wait; }
int lift_overlay_auto_boost(const LiftOverlay *s,uint64_t now) { return s->io_last && now>=s->io_last && now-s->io_last<1000000000ull; }
int lift_overlay_apm_want(unsigned mode,int recent_io) { (void)recent_io; return mode==1; }
void lift_overlay_boot_resolution(LiftOverlay *s) { s->resolution_applied=s->config.resolution; }
int lift_overlay_resolution_line(char *dst,size_t n,unsigned pending,unsigned applied) {
 return snprintf(dst,n,"Resolucion < %s >\nPerfil arranque: %s\nrequiere reiniciar%s",pending?"720p fijo":"Original",applied?"720p fijo":"Original",pending!=applied?" (pendiente)":"");
}
int lift_overlay_parse(LiftOverlayConfig *c,const char *text) {
 unsigned h,a,f,r=1000,res=0,ins=0; int end=0;
 if(sscanf(text,"hud=%u\napm=%u\nfps=%u%n",&h,&a,&f,&end)!=3)return 0;
 const char *tail=text+end; while(*tail=='\n'||*tail==' '||*tail=='\r')++tail;
 if(*tail && !strncmp(tail,"refresh_ms=",11)) {
  int used=0;if(sscanf(tail,"refresh_ms=%u%n",&r,&used)!=1)return 0;tail+=used;
  while(*tail=='\n'||*tail==' '||*tail=='\r')++tail;
 }
 if(*tail && !strncmp(tail,"resolution=",11)) {
  int used=0;if(sscanf(tail,"resolution=%u%n",&res,&used)!=1)return 0;tail+=used;
  while(*tail=='\n'||*tail==' '||*tail=='\r')++tail;
 }
 if(*tail) {int used=0;if(sscanf(tail,"instrumentation=%u%n",&ins,&used)!=1)return 0;tail+=used;while(*tail=='\n'||*tail==' '||*tail=='\r')++tail;if(*tail)return 0;}
 if(h>2 || a>2 || (f!=30 && f!=40 && f!=50 && f!=60) || (r!=500 && r!=1000 && r!=2000) || res>1 || ins>1)return 0;
 *c=(LiftOverlayConfig){h,a,f,r,res,ins}; return 1;
}
int lift_overlay_format(const LiftOverlayConfig *c,char *dst,size_t n) { return snprintf(dst,n,"hud=%u\napm=%u\nfps=%u\nrefresh_ms=%u\nresolution=%u\ninstrumentation=%u\n",c->hud,c->apm,c->fps,c->refresh_ms,c->resolution,c->instrumentation); }
/* Single writer (overlay input thread). Never replace a destination with rename:
 * Horizon rejects that operation. .bak remains the recovery copy across commit
 * and readback, including a boot which itself recovered from .bak. */
static int config_error(const char *stage,int error,unsigned rc) {
 if(!error)error=EIO;
#ifdef __SWITCH__
 lift_overlay_log("OVERLAY CONFIG_IO stage=%s errno=%d rc=0x%08x",stage,error,rc);
#else
 fprintf(stderr,"OVERLAY CONFIG_IO stage=%s errno=%d rc=0x%08x\n",stage,error,rc);
#endif
 errno=error; return 0;
}
#ifndef LIFT_CONFIG_COMMIT
#ifdef __SWITCH__
#define LIFT_CONFIG_COMMIT() fsdevCommitDevice("sdmc")
#else
#define LIFT_CONFIG_COMMIT() 0u
#endif
#endif
static int config_commit(const char *stage) {
 unsigned rc=LIFT_CONFIG_COMMIT();
 return rc?config_error(stage,EIO,rc):1;
}
static int config_read(LiftOverlayConfig *c,const char *path,const char *stage) {
 FILE *f=fopen(path,"r"); if(!f)return config_error(stage,errno,0);
 char b[160]; errno=0; size_t n=fread(b,1,sizeof(b)-1,f);
 int error=ferror(f)?(errno?errno:EIO):!feof(f)?(errno?errno:EINVAL):0;
 if(error)config_error(stage,error,0);
 if(fclose(f)!=0) {int e=errno;config_error(stage,e,0);if(!error)error=e;}
 b[n]=0;
 if(!error && (memchr(b,0,n) || !lift_overlay_parse(c,b))) {
  error=EINVAL;config_error(stage,error,0);
 }
 if(error) {errno=error;return 0;}return 1;
}
static int config_remove(const char *path,const char *stage) {
 if(remove(path)==0 || errno==ENOENT)return 1;
 return config_error(stage,errno,0);
}
static int config_rename(const char *from,const char *to,const char *stage) {
 return rename(from,to)==0?1:config_error(stage,errno,0);
}
int lift_overlay_save(const LiftOverlayConfig *c,const char *path) {
 char tmp[512],backup[512],buf[128]; LiftOverlayConfig old,back,check;
 int plen=snprintf(tmp,sizeof tmp,"%s.tmp",path);
 int blen=snprintf(backup,sizeof backup,"%s.bak",path);
 int n=lift_overlay_format(c,buf,sizeof buf);
 if(plen<0 || (size_t)plen>=sizeof tmp || blen<0 || (size_t)blen>=sizeof backup || n<0 || (size_t)n>=sizeof buf)
  return config_error("paths",ENAMETOOLONG,0);
 if(!lift_overlay_parse(&check,buf))return config_error("input",EINVAL,0);
 int primary=config_read(&old,path,"read_primary"), pe=errno;
 if(!primary && pe!=ENOENT && pe!=EINVAL)return 0;
 int recovery=config_read(&back,backup,"read_backup"), be=errno;
 if(!recovery && be!=ENOENT && be!=EINVAL)return 0;
 /* Confirm the currently valid primary BEFORE retiring a previous backup.
  * No rollback or cleanup ever deletes the sole known valid old config. */
 if(primary) {
  if(!config_commit("commit_old") || !config_read(&check,path,"verify_old"))return 0;
  if(memcmp(&check,&old,sizeof old))return config_error("verify_old_value",EIO,0);
  if(!config_remove(backup,"retire_backup"))return 0;
  if(!config_rename(path,backup,"backup_primary"))return 0;
  recovery=1;
 } else if(pe!=ENOENT) {
  if(!recovery)return config_error("no_valid_recovery",EINVAL,0);
  if(!config_remove(path,"retire_invalid_primary"))return 0;
 } else if(!recovery && be!=ENOENT) {
  return config_error("invalid_backup",EINVAL,0);
 }
 FILE *f=fopen(tmp,"w"); if(!f)return config_error("open_tmp",errno,0);
 int ok=1;
 if(fwrite(buf,1,(size_t)n,f)!=(size_t)n)ok=config_error("write_tmp",errno,0);
 if(ok && fflush(f)!=0)ok=config_error("flush_tmp",errno,0);
 if(ok && fsync(fileno(f))!=0)ok=config_error("sync_tmp",errno,0);
 int saved=errno;
 if(fclose(f)!=0) {int e=errno;config_error("close_tmp",e,0);if(ok)saved=e;ok=0;}
 if(!ok) {errno=saved;return 0;}
 if(!config_read(&check,tmp,"verify_tmp"))return 0;
 if(memcmp(&check,c,sizeof check))return config_error("verify_tmp_value",EIO,0);
 if(!config_rename(tmp,path,"publish"))return 0;
 ok=config_commit("commit_new");
 if(ok)ok=config_read(&check,path,"verify_new");
 if(ok && memcmp(&check,c,sizeof check))ok=config_error("verify_new_value",EIO,0);
 if(ok)return 1;
 saved=errno;
 if(recovery) {
  /* Keep .bak in place even if rollback or its commit fails. On restart the
   * loader can recover it without a destructive rename over a destination. */
  if(config_remove(path,"rollback_remove"))config_commit("commit_rollback");
 }
 errno=saved; return 0;
}
int lift_overlay_load(LiftOverlayConfig *c,const char *path) {
 LiftOverlayConfig value;
 if(config_read(&value,path,"load_primary")) {*c=value;return 1;}
 char backup[512];int n=snprintf(backup,sizeof backup,"%s.bak",path);
 if(n<0 || (size_t)n>=sizeof backup)return config_error("load_paths",ENAMETOOLONG,0);
 if(!config_read(&value,backup,"load_backup"))return 0;
 *c=value;return 1;
}

int lift_overlay_format_change(char *out,size_t n,uint64_t ts,const char *option,unsigned old,unsigned value) {return snprintf(out,n,"OVERLAY CHANGE ts=%llu option=%s old=%u new=%u",(unsigned long long)ts,option,old,value);}
int lift_overlay_format_mark(char *dst,size_t n,unsigned marker,uint64_t timestamp) { return snprintf(dst,n,"OVERLAY MARK tramo=%u ts=%llu",marker,(unsigned long long)timestamp); }
#ifdef __SWITCH__
#include <switch.h>
#include <stdarg.h>
#include "lift_session.h"
#include <time.h>
#include <unistd.h>
#include <errno.h>
static FILE *g_overlay_log;
void lift_overlay_log(const char *fmt, ...) {
 char text[512]; va_list ap; va_start(ap,fmt); int n=vsnprintf(text,sizeof(text),fmt,ap); va_end(ap); if(n<0)return;
 printf("%s\n",text); fflush(stdout);
 lift_session_log_line(text);
 if(g_overlay_log) { fprintf(g_overlay_log,"%s\n",text); fflush(g_overlay_log); fsync(fileno(g_overlay_log)); }
}
static LiftOverlay g_ui;
void lift_overlay_runtime_filter_pad(uint64_t *buttons,int32_t *lx,int32_t *ly,int32_t *rx,int32_t *ry) {
 lift_overlay_filter_pad(&g_ui,buttons,lx,ly,rx,ry);
}
static LiftOverlay g_present;
static unsigned g_refresh_ms=1000;
unsigned lift_overlay_refresh_ms(void) { return __atomic_load_n(&g_refresh_ms,__ATOMIC_ACQUIRE); }
static unsigned g_hud=1, g_apm, g_fps=60, g_open, g_submenu, g_selected, g_marker, g_revision;
static unsigned g_resolution_pending, g_resolution_applied, g_resolution_error, g_config_save_error;
static const char *const config_path="sdmc:/me1/overlay.cfg";
static void runtime_save(void) {
 int ok=lift_overlay_save(&g_ui.config,config_path);
 LiftOverlayConfig stored;
 if(ok && (!lift_overlay_load(&stored,config_path) || memcmp(&stored,&g_ui.config,sizeof stored))) {errno=EIO;ok=0;}
 int error=ok?0:errno;
 __atomic_store_n(&g_config_save_error,!ok,__ATOMIC_RELEASE);
 lift_overlay_log("OVERLAY CONFIG_SAVE path=%s ok=%d errno=%d pending=%u applied_boot=%u",config_path,ok,error,g_ui.config.resolution,g_resolution_applied);
}
void lift_overlay_resolution_result(int accepted) {__atomic_store_n(&g_resolution_error,!accepted,__ATOMIC_RELEASE);}
unsigned lift_overlay_resolution_mode(void) {return g_resolution_applied;}
static unsigned g_apm_rc, g_apm_active=3;
static uint64_t g_io_last;
static uint64_t g_io_bytes, g_last_frame, g_low, g_frame;
static uint64_t g_frame_token=UINT64_MAX;
static unsigned g_present_lock;
static int g_battery=-1, g_temp=-100000, g_docked=-1;
extern unsigned lift_overlay_shader_count(void) __attribute__((weak));
static uint64_t runtime_now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC,&t); return (uint64_t)t.tv_sec*1000000000ull+(uint64_t)t.tv_nsec; }
void lift_overlay_runtime_init(void) {
 lift_overlay_init(&g_ui); lift_overlay_init(&g_present);
 char path[512]; if(lift_session_path(path,sizeof(path),"overlay.log")) g_overlay_log=fopen(path,"a");
 LiftOverlayConfig c; int loaded=lift_overlay_load(&c,config_path); int load_error=loaded?0:errno; if(loaded) g_ui.config=c;
 lift_overlay_log("OVERLAY CONFIG_LOAD path=%s ok=%d errno=%d resolution=%u",config_path,loaded,load_error,g_ui.config.resolution);
 g_ui.config.apm=0;
 lift_instrumentation_set(g_ui.config.instrumentation);
 lift_overlay_boot_resolution(&g_ui);
 g_resolution_applied=g_ui.resolution_applied;
 __atomic_store_n(&g_resolution_pending,g_ui.config.resolution,__ATOMIC_RELEASE);
 lift_overlay_log("RESOLUTION BOOT profile=%s targets_unverified=1",g_resolution_applied?"fixed720":"Original");
 __atomic_store_n(&g_refresh_ms,g_ui.config.refresh_ms,__ATOMIC_RELEASE); __atomic_store_n(&g_hud,g_ui.config.hud,__ATOMIC_RELEASE); __atomic_store_n(&g_apm,g_ui.config.apm,__ATOMIC_RELEASE); __atomic_store_n(&g_fps,g_ui.config.fps,__ATOMIC_RELEASE);
}
uint32_t lift_overlay_runtime_input(uint32_t b,uint64_t now) {
 LiftOverlayConfig old=g_ui.config; unsigned marker=g_ui.marker, selected=g_ui.selected, was_open=g_ui.open, was_submenu=g_ui.submenu; char olddiag[128]={0}; if(was_submenu && lift_overlay_diagnostic_line) lift_overlay_diagnostic_line(selected,olddiag,sizeof olddiag); uint32_t down=b & ~(uint32_t)g_ui.previous;
 uint32_t out=lift_overlay_input(&g_ui,b,now);
 if(was_open!=g_ui.open || (g_ui.open && (down&(OVERLAY_UP|OVERLAY_DOWN|OVERLAY_LEFT|OVERLAY_RIGHT|OVERLAY_A|OVERLAY_B)))) __atomic_fetch_add(&g_revision,1,__ATOMIC_RELEASE);
 __atomic_store_n(&g_open,g_ui.open,__ATOMIC_RELEASE); __atomic_store_n(&g_submenu,g_ui.submenu,__ATOMIC_RELEASE); __atomic_store_n(&g_selected,g_ui.selected,__ATOMIC_RELEASE); __atomic_store_n(&g_marker,g_ui.marker,__ATOMIC_RELEASE);
 if(memcmp(&old,&g_ui.config,sizeof(old))) {
  __atomic_store_n(&g_refresh_ms,g_ui.config.refresh_ms,__ATOMIC_RELEASE); __atomic_store_n(&g_hud,g_ui.config.hud,__ATOMIC_RELEASE); __atomic_store_n(&g_apm,g_ui.config.apm,__ATOMIC_RELEASE); __atomic_store_n(&g_fps,g_ui.config.fps,__ATOMIC_RELEASE);
  __atomic_store_n(&g_resolution_pending,g_ui.config.resolution,__ATOMIC_RELEASE);
  char change[160];
  if(old.resolution!=g_ui.config.resolution){lift_overlay_format_change(change,sizeof change,now,"Resolucion_requiere_reiniciar",old.resolution,g_ui.config.resolution);lift_overlay_log("%s applied_boot=%u",change,g_resolution_applied);}
  if(old.refresh_ms!=g_ui.config.refresh_ms){lift_overlay_format_change(change,sizeof change,now,"Refresco_monitor_ms",old.refresh_ms,g_ui.config.refresh_ms);lift_overlay_log("%s",change);}
  if(old.hud!=g_ui.config.hud){lift_overlay_format_change(change,sizeof change,now,"Monitor",old.hud,g_ui.config.hud);lift_overlay_log("%s",change);}
  if(old.apm!=g_ui.config.apm){lift_overlay_format_change(change,sizeof change,now,"Energia",old.apm,g_ui.config.apm);lift_overlay_log("%s",change);}
  if(old.fps!=g_ui.config.fps){lift_overlay_format_change(change,sizeof change,now,"Limite",old.fps,g_ui.config.fps);lift_overlay_log("%s",change);}
  if(old.instrumentation!=g_ui.config.instrumentation){lift_instrumentation_set(g_ui.config.instrumentation);lift_overlay_log("OVERLAY INSTRUMENTATION light=%u generation=%llu",g_ui.config.instrumentation,(unsigned long long)(lift_instrumentation_state()>>1));}
  runtime_save();
 }
 if(was_open && was_submenu && (selected<4 || selected==8 || selected==9) && (down&(OVERLAY_LEFT|OVERLAY_RIGHT)) && lift_overlay_diagnostic_line) {char newdiag[128]={0};lift_overlay_diagnostic_line(selected,newdiag,sizeof newdiag);lift_overlay_log("OVERLAY CHANGE ts=%llu option=Avanzado_%u old=%s new=%s",(unsigned long long)now,selected,olddiag,newdiag);}
 if(was_open && !was_submenu && selected==5 && (down&OVERLAY_A)) {lift_overlay_log("OVERLAY RESET_DEFAULTS ts=%llu",(unsigned long long)now); runtime_save();}
 if(marker!=g_ui.marker) { lift_overlay_log("PF_CONFIG scene=Normandy default_sampling=OFF explicit_mark=%u ts=%llu hz=100 duration_s=45 energy=%u",g_ui.marker,(unsigned long long)now,g_ui.config.apm); char msg[96]; lift_overlay_format_mark(msg,sizeof(msg),g_ui.marker,now); lift_overlay_log("%s",msg); }
 return out;
}
void lift_overlay_note_disk_read(size_t bytes) { if(bytes){__atomic_fetch_add(&g_io_bytes,bytes,__ATOMIC_RELAXED);__atomic_store_n(&g_io_last,runtime_now(),__ATOMIC_RELEASE);} }
uint64_t lift_overlay_disk_read_time(void){return __atomic_load_n(&g_io_last,__ATOMIC_ACQUIRE);}
uint64_t lift_overlay_disk_read_bytes(void) { return __atomic_load_n(&g_io_bytes,__ATOMIC_RELAXED); }
unsigned lift_overlay_selected_row(void) { return __atomic_load_n(&g_open,__ATOMIC_ACQUIRE) ? __atomic_load_n(&g_selected,__ATOMIC_RELAXED) : (unsigned)-1; }
unsigned lift_overlay_is_open(void) {return __atomic_load_n(&g_open,__ATOMIC_ACQUIRE);}
unsigned lift_overlay_revision(void) { return __atomic_load_n(&g_revision,__ATOMIC_ACQUIRE); }
unsigned lift_overlay_hud_mode(void) { return __atomic_load_n(&g_hud,__ATOMIC_ACQUIRE); }
unsigned lift_overlay_apm_mode(void) { return __atomic_load_n(&g_apm,__ATOMIC_ACQUIRE); }
void lift_overlay_set_apm_result(int active,unsigned rc) { __atomic_store_n(&g_apm_active,(unsigned)active,__ATOMIC_RELAXED); __atomic_store_n(&g_apm_rc,rc,__ATOMIC_RELEASE); }
void lift_overlay_present(uint64_t now) {
 unsigned fps=__atomic_load_n(&g_fps,__ATOMIC_ACQUIRE); if(g_present.config.fps!=fps) {g_present.config.fps=fps;g_present.next_frame=0;}
 uint64_t wait=lift_overlay_pace(&g_present,now); if(wait) svcSleepThread((s64)wait);
 static uint64_t generation=UINT64_MAX;uint64_t token=lift_instrumentation_token();
 if(token!=generation){generation=token;g_present.interval_ns=g_present.interval_frames=g_present.count=g_present.cursor=0;g_last_frame=0;__atomic_store_n(&g_frame,0,__ATOMIC_RELAXED);__atomic_store_n(&g_low,0,__ATOMIC_RELAXED);}
 now=runtime_now(); if(g_last_frame && now>g_last_frame) { lift_overlay_frame(&g_present,now-g_last_frame); } g_last_frame=now;
 /* Only additions per frame; division and sorting occur at monitor cadence. */
 if(g_present.interval_ns >= (uint64_t)lift_overlay_refresh_ms()*1000000ull) {
  __atomic_store_n(&g_frame,g_present.interval_ns/g_present.interval_frames,__ATOMIC_RELAXED);
  __atomic_store_n(&g_low,lift_overlay_low_ns(&g_present),__ATOMIC_RELAXED);
  __atomic_store_n(&g_frame_token,token,__ATOMIC_RELEASE);
  if(pf_switch_status && !strcmp(pf_switch_status(),"RUN"))lift_overlay_log("PF_FRAME scene=Normandy ts=%llu frame_ns=%llu frames=%llu energy=%u",(unsigned long long)now,(unsigned long long)(g_present.interval_ns/g_present.interval_frames),(unsigned long long)g_present.interval_frames,lift_overlay_apm_mode());
  g_present.interval_ns=0; g_present.interval_frames=0; g_present.count=0; g_present.cursor=0;
 }
    __atomic_store_n(&g_present_lock,0,__ATOMIC_RELEASE);
}
void lift_overlay_get_hud_lines(char *dst,size_t n) {
 if(!dst||!n)return;
 static uint64_t last_sample, low, frame, gpu_clock;
 static unsigned shaders, cpu, gpu, emc, clkrc;
 static int b=-1,t=-100000,dock=-1;
 uint64_t now=runtime_now();
 static uint64_t generation=UINT64_MAX;uint64_t token=lift_instrumentation_token();if(token!=generation){generation=token;last_sample=0;low=frame=gpu_clock=0;shaders=cpu=gpu=emc=clkrc=0;}
 if(!last_sample || now-last_sample>=(uint64_t)lift_overlay_refresh_ms()*1000000ull) {
  last_sample=now; low=__atomic_load_n(&g_low,__ATOMIC_RELAXED); frame=__atomic_load_n(&g_frame,__ATOMIC_RELAXED);
  if(__atomic_load_n(&g_frame_token,__ATOMIC_ACQUIRE)!=token)low=frame=0;
  if(lift_instrumentation_full()) {
  shaders=lift_overlay_shader_count?lift_overlay_shader_count():0;
  b=__atomic_load_n(&g_battery,__ATOMIC_RELAXED); t=__atomic_load_n(&g_temp,__ATOMIC_RELAXED); dock=__atomic_load_n(&g_docked,__ATOMIC_RELAXED);
  extern void lift_perf_clock_format(char *,size_t); char clocks[160]; lift_perf_clock_format(clocks,sizeof clocks);
  (void)sscanf(clocks,"clk_cpu_mhz=%u clk_gpu_mhz=%u clk_emc_mhz=%u clk_rc=0x%x",&cpu,&gpu,&emc,&clkrc);
  gpu_clock=lift_overlay_clk_gpu_mhz();
  }
 }
 unsigned mode=lift_overlay_hud_mode(),open=__atomic_load_n(&g_open,__ATOMIC_ACQUIRE);
 if(!mode && !open) { snprintf(dst,n,"PF %s %s mark=%s",pf_switch_status?pf_switch_status():"OFF",pf_switch_reason?pf_switch_reason():"NONE",pf_switch_mark_result?pf_switch_mark_result():"WAIT"); return; }
 unsigned fps=__atomic_load_n(&g_fps,__ATOMIC_RELAXED), apm=lift_overlay_apm_mode(),rc=__atomic_load_n(&g_apm_rc,__ATOMIC_ACQUIRE),active=__atomic_load_n(&g_apm_active,__ATOMIC_RELAXED);
 char bat[24],temp[24];
 if(b<0) snprintf(bat,sizeof(bat),"--"); else snprintf(bat,sizeof(bat),"%d%%",b);
 if(t==-100000) snprintf(temp,sizeof(temp),"--"); else snprintf(temp,sizeof(temp),"%dC",t/1000);

 snprintf(dst,n,"%sFPS %.1f %.1fms 1%%LOW %.1f SHADERS(%u)\n%s%s%s%s%s",open?"Menu rapido\n":"",frame?1000000000.0/(double)frame:0.0,(double)frame/1000000.0,low?1000000000.0/(double)low:0.0,shaders,mode==2?(dock<0?"MODE -- ":dock?"DOCK ":"PORTABLE "):"",mode==2?"APM ":"",mode==2?(active==3?"-- ":active==2?"FASTLOAD ":active==1?"TYPE2 ":"NORMAL "):"",mode==2?bat:"",mode==2?temp:"");
 if(!lift_instrumentation_full())snprintf(dst,n,"%sFPS %.1f %.1fms\nN/D: ligera",open?"Menu rapido\n":"",frame?1e9/(double)frame:0.0,frame/1e6);
 if(!frame)snprintf(dst,n,"preparando ventana");
 if(mode==2 && lift_instrumentation_full()) { size_t used=strlen(dst); if(used<n) snprintf(dst+used,n-used," rc=%08x",rc); }
 if(lift_instrumentation_full()) { size_t used=strlen(dst); if(used<n)snprintf(dst+used,n-used,"\nCPU %u GPU %u EMC %u MHZ RC %08X",cpu,gpu,emc,clkrc); }
 if(open) {
  extern uint64_t lift_overlay_clk_gpu_mhz(void);
  snprintf(dst,n,"Menu rapido\nFPS %.1f %.1fms GPU %lluMHz BAT %s",frame?1000000000.0/(double)frame:0.0,(double)frame/1000000.0,(unsigned long long)gpu_clock,bat);
  if(!lift_instrumentation_full())snprintf(dst,n,"Menu rapido\nFPS %.1f %.1fms\nN/D: ligera",frame?1e9/(double)frame:0.0,frame/1e6);
  if(!frame)snprintf(dst,n,"Menu rapido\npreparando ventana%s",lift_instrumentation_full()?"":"\nN/D: ligera");
  unsigned sel=__atomic_load_n(&g_selected,__ATOMIC_RELAXED), sub=__atomic_load_n(&g_submenu,__ATOMIC_RELAXED); char rows[12][128]={{0}};
  size_t menu_count=0; const OverlayMenuRow *menu_rows=overlay_menu_rows(sub,&menu_count);
  for(size_t pos=0;pos<menu_count && pos<12;pos++) {
   unsigned id=menu_rows[pos].id; char *row=rows[pos]; char val[96]={0};
   if(sub && (id==0 || id==1 || id==2 || id==3 || id==8 || id==9 || id==4 || id==7) && lift_overlay_diagnostic_line) lift_overlay_diagnostic_line(id,val,sizeof val);
   if(!sub) {
    switch(id) {
     case 0: snprintf(row,128,"Monitor < %s >",mode==0?"Oculto":mode==1?"Basico":"Completo"); break;
     case 1: snprintf(row,128,"Energia < %s > rc %08x",apm==0?"Normal":apm==1?"Alto":"Carga",rc); break;
     case 2: snprintf(row,128,"Limite FPS < %u >",fps); break;
     case 3: snprintf(row,128,"%s Marcar Normandy 45 s [A]",pf_switch_status?pf_switch_status():"OFF"); break;
     case 5: snprintf(row,128,"Por defecto [A]"); break;
     default: snprintf(row,128,"Avanzado >"); break;
    }
   } else {
    switch(id) {
     case 0: snprintf(row,128,"Espera: %s",val); break;
     case 1: snprintf(row,128,"Control texturas: %s",val); break;
     case 2: snprintf(row,128,"Refresco compute: %s",val); break;
     case 3: snprintf(row,128,"Limpieza memoria: %s",val); break;
     case 5: snprintf(row,128,"Volcar informes [A]"); break;
     case 6: snprintf(row,128,"Refresco monitor < %s s >",lift_overlay_refresh_ms()==500?"0,5":lift_overlay_refresh_ms()==2000?"2":"1"); break;
     case 7: snprintf(row,128,"Capturar progreso [A] %s",lift_instrumentation_full()&&lift_overlay_diagnostic_line?val:""); break;
     case 8: snprintf(row,128,"Eventos EOS: %s",val); break;
     case 9: snprintf(row,128,"%s",val); break;
     case 10: { unsigned pending=__atomic_load_n(&g_resolution_pending,__ATOMIC_ACQUIRE); snprintf(row,128,"Resolucion < %s > arranque %s",pending?"720p fijo":"Original",g_resolution_applied?"720p fijo":"Original"); break; }
     case 11: snprintf(row,128,"Instrumentacion < %s >",lift_instrumentation_full()?"Completa":"Ligera"); break;
     default: snprintf(row,128,"%s",val); break;
    }
   }
   if(!menu_rows[pos].navigable) { size_t l=strlen(row); if(l+7<128) snprintf(row+l,128-l," [INFO]"); }
  }
  size_t used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\n%s",sub?"Avanzado":"Opciones");
  for(unsigned i=0;i<(sub?12u:6u);i++){used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\n%c %s",menu_rows[i].navigable && sel==menu_rows[i].id?'>':' ',rows[i]);}
  if(sub && !lift_instrumentation_full()){used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\nAVISO: informes y progreso requieren Completa");}
  if(__atomic_load_n(&g_config_save_error,__ATOMIC_ACQUIRE)){used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\nAVISO: config no guardada; reintente");}
  if(sub && __atomic_load_n(&g_resolution_pending,__ATOMIC_ACQUIRE)!=g_resolution_applied){used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\nAVISO: perfil cambia al reiniciar");}
  if(sub && __atomic_load_n(&g_resolution_error,__ATOMIC_ACQUIRE)){used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\nAVISO: perfil rechazado; ver log");}
 }
 {size_t used=strlen(dst);if(used<n)snprintf(dst+used,n-used,"\nPF %s %s mark=%s",pf_switch_status?pf_switch_status():"OFF",pf_switch_reason?pf_switch_reason():"NONE",pf_switch_mark_result?pf_switch_mark_result():"WAIT");}
}
void lift_overlay_sample_system(void) {
 if(!lift_instrumentation_full())return;
 static uint64_t last; uint64_t now=runtime_now(); if(last && now-last<1000000000ull)return;last=now;
 int dock=appletGetOperationMode()==AppletOperationMode_Console; __atomic_store_n(&g_docked,dock,__ATOMIC_RELAXED);
 __atomic_store_n(&g_battery,-1,__ATOMIC_RELAXED); __atomic_store_n(&g_temp,-100000,__ATOMIC_RELAXED);
 u32 bat; if(R_SUCCEEDED(psmInitialize())) { if(R_SUCCEEDED(psmGetBatteryChargePercentage(&bat))) __atomic_store_n(&g_battery,(int)bat,__ATOMIC_RELAXED); else __atomic_store_n(&g_battery,-1,__ATOMIC_RELAXED); psmExit(); }
 s32 temp; if(R_SUCCEEDED(tsInitialize())) { if(R_SUCCEEDED(tsGetTemperatureMilliC(TsLocation_Internal,&temp))) __atomic_store_n(&g_temp,temp,__ATOMIC_RELAXED); else __atomic_store_n(&g_temp,-100000,__ATOMIC_RELAXED); tsExit(); }
}
#endif
