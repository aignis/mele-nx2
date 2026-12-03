/* SPDX-License-Identifier: MIT */
#include "lift_calibration.h"
#include "lift_session.h"
#include "lift_guest_arena.h"
#include "cal_layout.h"
#include <switch.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
#include <time.h>
static LiftCalCapture capture;
static atomic_uint active;
static atomic_uint initialized, prior_inputs, clock_errors;
static uint64_t origin_us;
static FILE *output;
extern int lift_diag_enabled(void);
/* Arena allocation remains owned by runtime; no VM mutations or debug SVCs. */
static int read_guest(void *unused,uint64_t at,void *dst,size_t n){
 (void)unused;if(!guest || !at || at>=LIFT_GUEST_SIZE || n>LIFT_GUEST_SIZE-at)return 0;
 uintptr_t p=(uintptr_t)guest+(uintptr_t)at;if(p<(uintptr_t)guest)return 0;
 unsigned regions=0;unsigned char *out=dst;
 while(n){
  MemoryInfo mi;u32 page=0;if(++regions>4 || R_FAILED(svcQueryMemory(&mi,&page,p)) || !(mi.perm&Perm_R) || mi.addr>p || mi.size<=p-mi.addr)return 0;
  uint64_t available=mi.size-(p-mi.addr);size_t step=available<n?(size_t)available:n;
  memcpy(out,(const void*)p,step);out+=step;p+=step;n-=step;
 }
 return 1;
}
static int source_matches(void){
 FILE *f=fopen("sdmc:/me1/guest_image.bin","rb");if(!f)return 0;
 Sha256Context ctx;sha256ContextCreate(&ctx);unsigned char buf[4096],hash[32];size_t n;uint64_t total=0;
 while((n=fread(buf,1,sizeof buf,f))!=0){total+=n;if(total>cal_layout.image_size){fclose(f);return 0;}sha256ContextUpdate(&ctx,buf,n);}
 int ok=!ferror(f)&&total==cal_layout.image_size;fclose(f);sha256ContextGetHash(&ctx,hash);return ok&&!memcmp(hash,cal_layout.image_sha,32);
}
static void calibration_init_impl(void){
 FILE *flag=fopen("sdmc:/me1/calibration.enable","rb");if(!flag)return;
 char text[64]={0};size_t n=fread(text,1,sizeof text-1,flag);int ok=!ferror(flag);fclose(flag);
 if(!ok || n!=strlen("T2717 CALIBRATION ONLY\n") || strcmp(text,"T2717 CALIBRATION ONLY\n"))return;
 char path[512];if(!lift_session_path(path,sizeof path,"calibration.jsonl"))return;
 int fd=open(path,O_WRONLY|O_CREAT|O_EXCL,0666);if(fd<0)return;output=fdopen(fd,"w");if(!output){close(fd);return;}
 FILE *auto_cfg=fopen("sdmc:/me1/autobench.cfg","rb");int conflict=auto_cfg!=0;if(auto_cfg)fclose(auto_cfg);
 ok=!conflict && !lift_diag_enabled() && source_matches();
 unsigned prior=atomic_load(&prior_inputs);
 ok=ok&&!prior;
 fprintf(output,"{\"format\":\"T2717_CALIBRATION\",\"version\":2,\"mode\":\"CALIBRATION_NOT_MEASUREMENT\",\"build\":\"%s\",\"run\":\"%s\",\"source_image_match\":%d,\"autobench_conflict\":%d,\"prior_inputs\":%u}\n",lift_session_build(),lift_session_run(),ok,conflict,prior);
 if(fflush(output)||fsync(fileno(output)))ok=0;
 struct timespec start;
 if(clock_gettime(CLOCK_MONOTONIC,&start))ok=0;
 else origin_us=(uint64_t)start.tv_sec*1000000+(uint64_t)start.tv_nsec/1000;
 lift_cal_start(&capture,ok);atomic_store_explicit(&active,ok,memory_order_release);
 if(!ok){fputs("{\"status\":\"DISABLED_INVALID_SOURCE_OR_MODE\"}\n",output);fclose(output);output=0;}
 lift_session_log_line(ok?"CALIBRATION enabled NOT_PERFORMANCE_DATA":"CALIBRATION rejected source_or_mode");
}
void lift_calibration_init(void){
 /* Must run before threadStart: all premature hook calls invalidate the run. */
 unsigned expected=0;
 if(!atomic_compare_exchange_strong(&initialized,&expected,1))return;
 calibration_init_impl();
 atomic_store_explicit(&initialized,2,memory_order_release);
}
void lift_calibration_delivered(const void *serialized,int clock_is_monotonic){
 if(atomic_load_explicit(&initialized,memory_order_acquire)!=2){
  atomic_fetch_add(&prior_inputs,1);return;
 }
 if(!atomic_load_explicit(&active,memory_order_relaxed))return;
 if(!clock_is_monotonic){atomic_fetch_add(&clock_errors,1);return;}
 const unsigned char *p=serialized;LiftCalEvent e={0};
 memcpy(&e.buttons,p,4);memcpy(e.axes,p+4,6);e.connected=p[76];memcpy(&e.us,p+80,8);lift_cal_note(&capture,&e);
}
void lift_calibration_marker(unsigned marker,uint64_t ns){
 if(!atomic_exchange_explicit(&active,0,memory_order_acq_rel))return;
 atomic_store(&capture.enabled,0);
 struct timespec stamp;int clock_ok=clock_gettime(CLOCK_MONOTONIC,&stamp)==0;
 uint64_t mono_us=clock_ok?(uint64_t)stamp.tv_sec*1000000+(uint64_t)stamp.tv_nsec/1000:0;
 uint64_t pair_ns=armTicksToNs(armGetSystemTick());
 LiftCalEvent events[LIFT_CAL_EVENTS];unsigned n=0,dropped=0;
 int stable=lift_cal_copy(&capture,events,&n,&dropped);int anchors=1;
 /* Explicit capture origin before guest startup, not inferred by a converter.
  * No guest input had been delivered at origin; the first delivered sample is
  * recorded independently as initial state. Both use CLOCK_MONOTONIC.
  * No E/S or extra clock reads occur in the delivered-input hook. */
 if(stable&&n){
  const LiftCalEvent *e=&events[0];
  fprintf(output,"{\"origin_kind\":\"BEFORE_GUEST_INPUT\",\"origin_state\":\"NO_INPUT_DELIVERED\",\"origin_us\":%llu,\"initial_us\":%llu,\"input_clock\":\"CLOCK_MONOTONIC_US\",\"run\":\"%s\",\"build\":\"%s\",\"prior_inputs\":%u,\"clock_errors\":%u,\"initial_seq\":0,\"initial_state\":{\"buttons\":%u,\"axes\":[%u,%u,%u,%u,%u,%u],\"connected\":%u}}\n",(unsigned long long)origin_us,(unsigned long long)e->us,lift_session_run(),lift_session_build(),atomic_load(&prior_inputs),atomic_load(&clock_errors),e->buttons,e->axes[0],e->axes[1],e->axes[2],e->axes[3],e->axes[4],e->axes[5],e->connected);
 }
 fprintf(output,"{\"clock_pair_monotonic_us\":%llu,\"clock_pair_ticks_ns\":%llu,\"clock_pair_valid\":%d}\n",(unsigned long long)mono_us,(unsigned long long)pair_ns,clock_ok);
 for(unsigned i=0;i<sizeof cal_anchors/sizeof cal_anchors[0];i++){
  unsigned char bytes[24];if(!read_guest(0,cal_anchors[i].pc,bytes,cal_anchors[i].n)||memcmp(bytes,cal_anchors[i].bytes,cal_anchors[i].n))anchors=0;
 }
 LiftCalWitness w={0};strcpy(w.reason,"image_anchor_mismatch");if(anchors)w=lift_cal_witness(read_guest,0,&cal_layout);
 fprintf(output,"{\"marker\":%u,\"marker_ns\":%llu,\"input_complete\":%d,\"events\":%u,\"dropped\":%u,\"memory_anchors_match\":%d}\n",marker,(unsigned long long)ns,stable&&!dropped&&n&&!atomic_load(&prior_inputs)&&!atomic_load(&clock_errors),n,dropped,anchors);
 for(unsigned i=0;i<n;i++)fprintf(output,"{\"seq\":%u,\"us\":%llu,\"buttons\":%u,\"axes\":[%u,%u,%u,%u,%u,%u],\"connected\":%u}\n",i,(unsigned long long)events[i].us,events[i].buttons,events[i].axes[0],events[i].axes[1],events[i].axes[2],events[i].axes[3],events[i].axes[4],events[i].axes[5],events[i].connected);
 fprintf(output,"{\"typed_identity_valid\":%u,\"reason\":\"%s\",\"world\":%llu,\"world_name\":\"%s\",\"world_type\":\"%s\",\"engine\":%llu,\"engine_type\":\"%s\",\"reads\":%u,\"bytes\":%u,\"scene_ready\":null}\n",w.valid,w.reason,(unsigned long long)w.world,w.world_name,w.world_type,(unsigned long long)w.engine,w.engine_type,w.reads,w.bytes);
 int io=fflush(output)||fsync(fileno(output));fclose(output);output=0;
 lift_session_log_line(io?"CALIBRATION receipt_io_error INVALID":"CALIBRATION captured NOT_PERFORMANCE_DATA scene_ready=unknown");
}
