// SPDX-License-Identifier: MIT
#include "lift_overlay.h"
#include "lift_instrumentation.h"
#include "../../../renderer/switch_videocore/t1302/lift_hud_geometry.h"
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
/* Configuration IDs retain their original meanings; diagnostics use 100+bridge ID. */
static const OverlayMenuRow groups[]={{1001,1},{1002,1},{1003,1},{1004,1},{5,1}};
static const OverlayMenuRow game[]={{1,1},{2,1},{10,1}};
static const OverlayMenuRow monitor[]={{0,1},{6,1}};
static const OverlayMenuRow diagnostics[]={{3,1},{105,1},{107,1},{11,1},{104,0},{108,0}};
static const OverlayMenuRow graphics[]={{100,1},{108,1},{109,1},{101,1},{102,1},{103,1}};
static const OverlayMenuRow *overlay_menu_rows(unsigned group,size_t *count) {
 const OverlayMenuRow *p=groups;*count=sizeof groups/sizeof *p;
 switch(group){case 1:p=game;*count=sizeof game/sizeof *p;break;case 2:p=monitor;*count=sizeof monitor/sizeof *p;break;case 3:p=diagnostics;*count=sizeof diagnostics/sizeof *p;break;case 4:p=graphics;*count=sizeof graphics/sizeof *p;break;}return p;
}
static unsigned overlay_available(unsigned id) {
 if(id==105||id==107)return lift_instrumentation_full() && lift_overlay_diagnostic_action;
 if(id>=100 && id<200)return lift_overlay_diagnostic_action!=0;
 return 1;
}
unsigned lift_overlay_menu_count(unsigned group){size_t n;overlay_menu_rows(group,&n);return n;}
unsigned lift_overlay_menu_row(unsigned group,unsigned pos,unsigned *id,unsigned *nav){size_t n;const OverlayMenuRow *p=overlay_menu_rows(group,&n);if(pos>=n)return 0;if(id)*id=p[pos].id;if(nav)*nav=p[pos].navigable && overlay_available(p[pos].id);return 1;}
static unsigned overlay_menu_move(unsigned group,unsigned selected,int d){size_t n;const OverlayMenuRow *p=overlay_menu_rows(group,&n);size_t at=0;for(size_t i=0;i<n;i++)if(p[i].id==selected){at=i;break;}for(size_t i=0;i<n;i++){at=d>0?(at+1)%n:(at+n-1)%n;if(p[at].navigable&&overlay_available(p[at].id))return p[at].id;}return selected;}
void lift_overlay_init(LiftOverlay *s){memset(s,0,sizeof *s);s->config.hud=1;s->config.fps=60;s->config.refresh_ms=1000;s->selected=1001;}
uint32_t lift_overlay_input(LiftOverlay *s,uint32_t b,uint64_t now){
 const uint32_t chord=OVERLAY_ZL|OVERLAY_ZR|OVERLAY_MINUS,nav=OVERLAY_UP|OVERLAY_DOWN|OVERLAY_LEFT|OVERLAY_RIGHT|OVERLAY_A|OVERLAY_B;
 uint32_t down=b&~(uint32_t)s->previous;s->previous=b;
 if((b&chord)==chord){if(!s->chord_armed){s->chord_start=now;s->chord_armed=1;}else if(s->chord_armed==1&&now>=s->chord_start&&now-s->chord_start>=1000000000ull){s->open=!s->open;s->chord_armed=2;}}else s->chord_armed=0;
 if(!s->open)return b;
 if(down&OVERLAY_B){if(s->submenu){s->selected=1000+s->submenu;s->submenu=0;}else s->open=0;}
 else if(down&OVERLAY_UP)s->selected=overlay_menu_move(s->submenu,s->selected,-1);
 else if(down&OVERLAY_DOWN)s->selected=overlay_menu_move(s->submenu,s->selected,1);
 else if(s->selected>=1001&&s->selected<=1004&&(down&(OVERLAY_A|OVERLAY_RIGHT))){s->submenu=s->selected-1000;size_t n;const OverlayMenuRow *p=overlay_menu_rows(s->submenu,&n);s->selected=p[0].id;}
 else if(overlay_available(s->selected)){
  int d=(down&OVERLAY_RIGHT)?1:(down&OVERLAY_LEFT)?-1:0;unsigned id=s->selected;
  if(d){switch(id){case 0:s->config.hud=(s->config.hud+3+d)%3;break;case 1:s->config.apm=(s->config.apm+4+d)%4;break;case 2:{int f=s->config.fps+d*10;s->config.fps=f<30?60:f>60?30:f;s->next_frame=0;break;}case 6:{unsigned v=s->config.refresh_ms;s->config.refresh_ms=d>0?(v==500?1000:v==1000?2000:500):(v==2000?1000:v==1000?500:2000);break;}case 10:s->config.resolution^=1;break;case 11:s->config.instrumentation^=1;break;default:if(id>=100&&id<200&&id!=105&&id!=107)lift_overlay_diagnostic_action(id-100,d);break;}}
  if(down&OVERLAY_A){if(id==3)s->marker++;else if(id==5){s->config=(LiftOverlayConfig){1,0,60,1000,0,0};s->next_frame=0;if(t8_diag_reset)t8_diag_reset();}else if(id==105||id==107)lift_overlay_diagnostic_action(id-100,1);}
 }
 return b&~nav;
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

static unsigned text_rows(const char *text,unsigned cols){char wrapped[4096];unsigned n=0;return lift_hud_wrap(wrapped,sizeof wrapped,text,cols,&n)?n:10000;}
static int menu_append(char *dst,size_t cap,const char *value){size_t n=strlen(dst);int r=snprintf(dst+n,cap-n,"%s%s",n?"\n":"",value);return r>=0&&(size_t)r<cap-n;}
void lift_overlay_format_menu(const LiftOverlay *s,const LiftOverlayMenuStatus *status,unsigned columns,unsigned budget,char *dst,size_t cap){
 static const char *names[]={"Opciones","Juego","Monitor","Diagnostico","Graficos avanzados"};
 char header[512],tail[1800],rows[12][256];size_t count;const OverlayMenuRow *items=overlay_menu_rows(s->submenu,&count);unsigned at=0;
 snprintf(header,sizeof header,"Menu / %s\n%s",names[s->submenu<=4?s->submenu:0],status->header);
 const char *help="A entrar / B cerrar";
 for(size_t i=0;i<count;i++){
  unsigned id=items[i].id;char value[160]={0};if(id==s->selected)at=i;
  if(id>=100&&id<200&&lift_overlay_diagnostic_line)lift_overlay_diagnostic_line(id-100,value,sizeof value);
  switch(id){
  case 1001:snprintf(rows[i],256,"Juego >");break;case 1002:snprintf(rows[i],256,"Monitor >");break;case 1003:snprintf(rows[i],256,"Diagnostico >");break;case 1004:snprintf(rows[i],256,"Graficos avanzados >");break;
  case 0:snprintf(rows[i],256,"Nivel < %s >",s->config.hud==0?"Oculto":s->config.hud==1?"Basico":"Completo");break;
  case 1:snprintf(rows[i],256,"Energia < %s >",s->config.apm==0?"Normal":s->config.apm==1?"Alto":s->config.apm==2?"Carga":"Auto");break;
  case 2:snprintf(rows[i],256,"Limite de FPS < %u >",s->config.fps);break;
  case 3:snprintf(rows[i],256,"Marcar tramo [A] / %u",s->marker);break;
  case 5:snprintf(rows[i],256,"Restaurar valores [A]");break;
  case 6:snprintf(rows[i],256,"Actualizacion < %s s >",s->config.refresh_ms==500?"0,5":s->config.refresh_ms==2000?"2":"1");break;
  case 10:snprintf(rows[i],256,"Resolucion al arrancar < %s >",s->config.resolution?"720p fijo":"Original");break;
  case 11:snprintf(rows[i],256,"Registro < %s >",s->config.instrumentation?"Ligero":"Completo");break;
  case 105:snprintf(rows[i],256,"Guardar informe [A]");break;
  case 107:snprintf(rows[i],256,"Capturar progreso [A] / %s",value);break;
  case 104:snprintf(rows[i],256,"Shaders (informacion): %s",value);break;
  case 100:snprintf(rows[i],256,"Fin de trabajo: %s",strchr(value,' ')?strchr(value,' ')+1:value);break;
  case 101:snprintf(rows[i],256,"Control de texturas: %s",strncmp(value,"Control texturas ",17)?value:value+17);break;
  case 102:snprintf(rows[i],256,"Actualizacion compute: %s",strchr(value,' ')?strchr(value,' ')+1:value);break;
  case 103:snprintf(rows[i],256,"Limpieza de memoria: %s",strchr(value,' ')?strchr(value,' ')+1:value);break;
  case 108:if(s->submenu!=3){char *c=strstr(value," CS=");if(c)*c=0;}snprintf(rows[i],256,"%s: %s",s->submenu==3?"Contadores de fin":"Eventos de fin",value);break;
  case 109:snprintf(rows[i],256,"%s",value);break;
  default:rows[i][0]=0;break;}
  if(items[i].navigable&&!overlay_available(id)){size_t n=strlen(rows[i]);snprintf(rows[i]+n,256-n," [no disponible]");}
 }
 unsigned selected=s->selected;
 if(selected==1)help="Arranque siempre Normal.\nAuto: lecturas 1 s; reposo tras 3 s.";
 else if(selected==10)help="Cambia al reiniciar.\nConserva la resolucion de esta sesion.";
 else if(selected==105||selected==107)help="A ejecutar. Requiere registro completo.";
 else if(selected==3)help="A anade una marca al registro de la sesion.";
 else if(s->submenu==4)help="Izquierda/derecha: cambiar modo.";
 else if(s->submenu)help="Izquierda/derecha cambia el valor seleccionado.";
 char detail[1400]={0};
 if(s->submenu==1)snprintf(detail,sizeof detail,"%s\nResolucion actual: %s\n%s\n",status->energy,s->resolution_applied?"720p fijo":"Original",s->config.resolution!=s->resolution_applied?"Pendiente: requiere reiniciar":"Perfil de arranque aplicado");
 snprintf(tail,sizeof tail,"%s%s%s%s",detail,status->save_error?"ERROR guardado: valor solo en esta sesion\n":"",status->apply_error?"ERROR resolucion: ver registro\n":"",help);
 unsigned used=text_rows(header,columns)+text_rows(tail,columns),space=budget>used?budget-used:0;
 char marked[512],wrapped[32768];unsigned counts[12];
 for(size_t i=0;i<count;i++){snprintf(marked,sizeof marked,"%c %.255s",i==at?'>':' ',rows[i]);counts[i]=text_rows(marked,columns);}
 if(!cap)return;dst[0]=0;
 if(counts[at]>space){snprintf(dst,cap,"ERROR viewport insuficiente");return;}
 unsigned first=at,last=at,total=counts[at];
 while(first&&total+counts[first-1]<=space){--first;total+=counts[first];}
 while(last+1<count&&total+counts[last+1]<=space){++last;total+=counts[last];}
 if(!menu_append(dst,cap,header))goto overflow;
 for(unsigned i=first;i<=last;i++){snprintf(marked,sizeof marked,"%c %.255s",i==at?'>':' ',rows[i]);if(!menu_append(dst,cap,marked))goto overflow;}
 if(!menu_append(dst,cap,tail))goto overflow;
 {unsigned n;if(!lift_hud_wrap(wrapped,sizeof wrapped,dst,columns,&n)||n>budget||strlen(wrapped)>=cap)goto overflow;memcpy(dst,wrapped,strlen(wrapped)+1);return;}
 overflow:snprintf(dst,cap,"ERROR buffer de menu");
}
void lift_overlay_update_read_time(uint64_t *last,uint64_t now,size_t bytes){
 if(!bytes)return;uint64_t old=__atomic_load_n(last,__ATOMIC_ACQUIRE);
 while(old<now&&!__atomic_compare_exchange_n(last,&old,now,0,__ATOMIC_RELEASE,__ATOMIC_ACQUIRE)){}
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
 if(h>2 || a>3 || (f!=30 && f!=40 && f!=50 && f!=60) || (r!=500 && r!=1000 && r!=2000) || res>1 || ins>1)return 0;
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
static unsigned g_budget_cols=42,g_budget_rows=58,g_budget_reserved;
void lift_overlay_set_hud_budget(unsigned columns,unsigned rows,unsigned reserved){__atomic_store_n(&g_budget_cols,columns,__ATOMIC_RELEASE);__atomic_store_n(&g_budget_rows,rows,__ATOMIC_RELEASE);__atomic_store_n(&g_budget_reserved,reserved,__ATOMIC_RELEASE);}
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
 LiftOverlayConfig old=g_ui.config; unsigned marker=g_ui.marker, selected=g_ui.selected, was_open=g_ui.open, was_submenu=g_ui.submenu; char olddiag[128]={0}; if(selected>=100 && selected<200 && lift_overlay_diagnostic_line) lift_overlay_diagnostic_line(selected-100,olddiag,sizeof olddiag); uint32_t down=b & ~(uint32_t)g_ui.previous;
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
 if(was_open && was_submenu && (selected>=100 && selected<110) && (down&(OVERLAY_LEFT|OVERLAY_RIGHT)) && lift_overlay_diagnostic_line) {char newdiag[128]={0};lift_overlay_diagnostic_line(selected-100,newdiag,sizeof newdiag);lift_overlay_log("OVERLAY CHANGE ts=%llu option=Avanzado_%u old=%s new=%s",(unsigned long long)now,selected,olddiag,newdiag);}
 if(was_open && !was_submenu && selected==5 && (down&OVERLAY_A)) {lift_overlay_log("OVERLAY RESET_DEFAULTS ts=%llu",(unsigned long long)now); runtime_save();}
 if(marker!=g_ui.marker) { char msg[96]; lift_overlay_format_mark(msg,sizeof(msg),g_ui.marker,now); lift_overlay_log("%s",msg); }
 return out;
}
void lift_overlay_note_disk_read(size_t bytes) { if(bytes){__atomic_fetch_add(&g_io_bytes,bytes,__ATOMIC_RELAXED);lift_overlay_update_read_time(&g_io_last,runtime_now(),bytes);} }
uint64_t lift_overlay_disk_read_time(void){return __atomic_load_n(&g_io_last,__ATOMIC_ACQUIRE);}
uint64_t lift_overlay_disk_read_bytes(void) { return __atomic_load_n(&g_io_bytes,__ATOMIC_RELAXED); }
unsigned lift_overlay_selected_row(void) { return __atomic_load_n(&g_open,__ATOMIC_ACQUIRE) ? __atomic_load_n(&g_selected,__ATOMIC_RELAXED) : (unsigned)-1; }
unsigned lift_overlay_is_open(void) {return __atomic_load_n(&g_open,__ATOMIC_ACQUIRE);}
unsigned lift_overlay_revision(void) { return __atomic_load_n(&g_revision,__ATOMIC_ACQUIRE); }
unsigned lift_overlay_hud_mode(void) { return __atomic_load_n(&g_hud,__ATOMIC_ACQUIRE); }
unsigned lift_overlay_apm_mode(void) { return __atomic_load_n(&g_apm,__ATOMIC_ACQUIRE); }
void lift_overlay_set_apm_result(int active,unsigned rc) {__atomic_store_n(&g_apm_active,(unsigned)active,__ATOMIC_RELAXED); __atomic_store_n(&g_apm_rc,rc,__ATOMIC_RELEASE);__atomic_fetch_add(&g_revision,1,__ATOMIC_RELEASE); }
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
 if(!mode && !open) { *dst=0; return; }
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
  LiftOverlay view={0};view.submenu=__atomic_load_n(&g_submenu,__ATOMIC_ACQUIRE);view.selected=__atomic_load_n(&g_selected,__ATOMIC_ACQUIRE);view.marker=__atomic_load_n(&g_marker,__ATOMIC_ACQUIRE);view.config=(LiftOverlayConfig){mode,apm,fps,lift_overlay_refresh_ms(),__atomic_load_n(&g_resolution_pending,__ATOMIC_ACQUIRE),!lift_instrumentation_full()};view.resolution_applied=g_resolution_applied;
  char heading[256],energy[640];extern void lift_perf_status_format(char*,size_t) __attribute__((weak));
  char clocks[160];extern void lift_perf_clock_format(char*,size_t);lift_perf_clock_format(clocks,sizeof clocks);unsigned c=0,g=0,e=0,r=0;sscanf(clocks,"clk_cpu_mhz=%u clk_gpu_mhz=%u clk_emc_mhz=%u clk_rc=0x%x",&c,&g,&e,&r);
  snprintf(heading,sizeof heading,"FPS %.1f / %.1f ms\nCPU %u GPU %u MHz / Bateria %s\nRelojes servicio rc=%08x",frame?1e9/frame:0.0,frame/1e6,c,g,bat,r);
  if(lift_perf_status_format)lift_perf_status_format(energy,sizeof energy);else snprintf(energy,sizeof energy,"Energia: estado no disponible / rc=%08x",rc);
  LiftOverlayMenuStatus status={heading,energy,__atomic_load_n(&g_config_save_error,__ATOMIC_ACQUIRE),__atomic_load_n(&g_resolution_error,__ATOMIC_ACQUIRE)};
  unsigned rows=__atomic_load_n(&g_budget_rows,__ATOMIC_ACQUIRE),reserved=__atomic_load_n(&g_budget_reserved,__ATOMIC_ACQUIRE);
  lift_overlay_format_menu(&view,&status,__atomic_load_n(&g_budget_cols,__ATOMIC_ACQUIRE),rows>reserved?rows-reserved:0,dst,n);
 }
}
void lift_overlay_sample_system(void) {
 if(!lift_instrumentation_full()&&!lift_overlay_is_open())return;
 static uint64_t last; uint64_t now=runtime_now(); if(last && now-last<1000000000ull)return;last=now;
 int dock=appletGetOperationMode()==AppletOperationMode_Console; __atomic_store_n(&g_docked,dock,__ATOMIC_RELAXED);
 __atomic_store_n(&g_battery,-1,__ATOMIC_RELAXED); __atomic_store_n(&g_temp,-100000,__ATOMIC_RELAXED);
 u32 bat; if(R_SUCCEEDED(psmInitialize())) { if(R_SUCCEEDED(psmGetBatteryChargePercentage(&bat))) __atomic_store_n(&g_battery,(int)bat,__ATOMIC_RELAXED); else __atomic_store_n(&g_battery,-1,__ATOMIC_RELAXED); psmExit(); }
 s32 temp; if(R_SUCCEEDED(tsInitialize())) { if(R_SUCCEEDED(tsGetTemperatureMilliC(TsLocation_Internal,&temp))) __atomic_store_n(&g_temp,temp,__ATOMIC_RELAXED); else __atomic_store_n(&g_temp,-100000,__ATOMIC_RELAXED); tsExit(); }
}
#endif
