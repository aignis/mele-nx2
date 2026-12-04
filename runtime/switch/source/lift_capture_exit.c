/* SPDX-License-Identifier: MIT */
#include "lift_capture_exit.h"
#include <stdatomic.h>
#include <errno.h>
#include <unistd.h>
#ifdef LIFT_CAPTURE_EXIT_TEST
#include <stdlib.h>
#include <string.h>
#endif
static atomic_uint expected,started,finished,opened,shown,revision,shown_revision,finalized;
static atomic_int first_error,claimed;
static atomic_uint_fast64_t shown_at;
static const char *first_stage="none";
extern void lift_capture_exit_finalize(void) __attribute__((weak));
static void record_error(const char *stage,int cause){
 int zero=0;if(atomic_compare_exchange_strong(&claimed,&zero,1)){
  first_stage=stage;atomic_store_explicit(&first_error,cause?cause:EIO,memory_order_release);
  atomic_fetch_add(&revision,1);atomic_store(&shown,0);
 }
}
int lift_capture_exit_begin(unsigned count){
 if(!count || atomic_load(&expected))return 0;
 atomic_store(&started,0);atomic_store(&finished,0);atomic_store(&opened,0);
 atomic_store(&shown,0);atomic_store(&first_error,0);atomic_store(&claimed,0);first_stage="none";
 atomic_store(&revision,0);atomic_store(&shown_revision,0);atomic_store(&finalized,0);
 atomic_store(&expected,count);return 1;
}
int lift_capture_io_adopt(FILE* f){
 if(!atomic_load(&expected))return 0;atomic_fetch_add(&started,1);
 if(f)atomic_fetch_add(&opened,1);else {record_error("adopt_missing",ENOENT);atomic_fetch_add(&finished,1);}return f!=0;
}
FILE *lift_capture_io_open(const char *path,const char *mode){
 FILE *f;
#ifdef LIFT_CAPTURE_EXIT_TEST
 if(getenv("T3173_FULL") && strstr(path,".profile.json"))f=fopen("/dev/full","w");else
#endif
 f=fopen(path,mode);
 int cause=errno;
 if(atomic_load(&expected)){
  atomic_fetch_add(&started,1);
  if(f)atomic_fetch_add(&opened,1);
  else {record_error("open",cause);atomic_fetch_add(&finished,1);}
 }
 return f;
}
int lift_capture_io_close_untracked(FILE *f){
 if(!f)return EOF;
 int rc=0;
 if(ferror(f)){record_error("write",errno);rc=EOF;}
 if(fflush(f)){record_error("flush",errno);rc=EOF;}
 if(fsync(fileno(f))){record_error("sync",errno);rc=EOF;}
 if(fclose(f)){record_error("close",errno);rc=EOF;}
 return rc;
}
int lift_capture_exit_active(void){return atomic_load(&expected)!=0;}
int lift_capture_exit_error(void){return atomic_load_explicit(&first_error,memory_order_acquire);}
const char *lift_capture_exit_error_stage(void){if(!lift_capture_exit_error())return "none";return first_stage;}
int lift_capture_exit_closed(void){unsigned n=atomic_load(&expected);return n && atomic_load(&started)==n && atomic_load(&finished)==n && !atomic_load(&opened);}
const char *lift_capture_exit_text(void){
 if(!atomic_load(&expected))return "";
 if(!lift_capture_exit_closed())return "CP: CERRANDO - escritura pendiente";
 return lift_capture_exit_error()?"CP: ERROR E/S - fallo de captura; salida automatica":"CP: CERRADO - resultado listo; salida automatica";
}
unsigned lift_capture_exit_revision(void){return atomic_load(&revision);}
void lift_capture_exit_presented_revision(uint64_t now,unsigned rev){
 if(!lift_capture_exit_closed()||rev!=atomic_load(&revision))return;
 if(!atomic_load(&shown)||atomic_load(&shown_revision)!=rev){atomic_store(&shown_at,now);atomic_store(&shown_revision,rev);atomic_store(&shown,1);}
}
/* Compatibility for serialized callers. New HUDs carry revision from text draw. */
void lift_capture_exit_presented(uint64_t now){lift_capture_exit_presented_revision(now,lift_capture_exit_revision());}
int lift_capture_exit_poll(uint64_t now){
 if(!lift_capture_exit_closed())return 0;
 unsigned zero=0;
 if(atomic_compare_exchange_strong(&finalized,&zero,1)){
  if(lift_capture_exit_finalize)lift_capture_exit_finalize();
  atomic_store(&finalized,2);
 }
 if(atomic_load(&finalized)!=2||!atomic_load(&shown)||atomic_load(&shown_revision)!=atomic_load(&revision))return 0;
 uint64_t start=atomic_load(&shown_at);return now>=start && now-start>=2000;
}

void lift_capture_io_report(const char *stage,int cause){record_error(stage,cause);}
int lift_capture_fd_close(int fd,const char *stage){
 if(fd<0)return 0;
 int rc=0;
 if(fsync(fd)){record_error(stage,errno);rc=-1;}
 if(close(fd)){record_error(stage,errno);rc=-1;}
 return rc;
}
int lift_capture_io_close(FILE *f){
 int rc=lift_capture_io_close_untracked(f);
 if(f && atomic_load(&expected)){atomic_fetch_sub(&opened,1);atomic_fetch_add(&finished,1);}
 return rc;
}

void lift_capture_io_fail(const char *stage,int cause){record_error(stage,cause);if(atomic_load(&expected)){atomic_fetch_add(&started,1);atomic_fetch_add(&finished,1);}}

/* T3298: separate image gate; calibration owns the end-of-windows signal. */
#include "lift_session.h"
static atomic_uint image_state;
static uint64_t image_mark;
int lift_capture_image_arm(uint64_t mark){
 unsigned zero=0;
 if(!lift_capture_exit_active() || atomic_load(&finished) || !atomic_compare_exchange_strong(&image_state,&zero,1))return 0;
 image_mark=mark;atomic_fetch_add(&expected,2);return 1;
}
void lift_capture_image_ready(void){unsigned one=1;atomic_compare_exchange_strong(&image_state,&one,2);}
int lift_capture_image_claim(uint64_t *mark){unsigned two=2;if(!atomic_compare_exchange_strong(&image_state,&two,3))return 0;*mark=image_mark;return 1;}
void lift_capture_image_fail(const char *stage,int cause){lift_capture_io_fail(stage,cause);lift_capture_io_fail(stage,cause);}
int lift_capture_image_save(const unsigned char *pixels,unsigned w,unsigned h,int bgra,uint64_t mark,uint64_t ns,uint64_t seq){
 if(!pixels||!w||!h||w>8192||h>8192){lift_capture_image_fail("image_dimensions",EINVAL);return 0;}
 size_t n=(size_t)w*h;int white=1;uint64_t hash=14695981039346656037ull;
 /* Hash stored PPM RGB payload with FNV-1a64 (not a cryptographic digest). */
 for(size_t i=0;i<n;i++)for(unsigned c=0;c<3;c++){unsigned char b=pixels[i*4+(bgra?2-c:c)];if(b!=255)white=0;hash=(hash^b)*1099511628211ull;}
 if(white){lift_capture_image_fail("image_white",EINVAL);return 0;}
 char path[512];if(!lift_session_path(path,sizeof path,"scene.ppm")){lift_capture_image_fail("image_path",EINVAL);return 0;}
 FILE*f=lift_capture_io_open(path,"wb");int ok=f!=0;
 if(f){if(fprintf(f,"P6\n%u %u\n255\n",w,h)<0)ok=0;for(size_t i=0;i<n;i++){unsigned char rgb[3]={pixels[i*4+(bgra?2:0)],pixels[i*4+1],pixels[i*4+(bgra?0:2)]};if(fwrite(rgb,1,3,f)!=3){ok=0;break;}}if(!ok)lift_capture_io_report("image_write",errno);if(lift_capture_io_close(f))ok=0;}
 if(!lift_session_path(path,sizeof path,"scene.json")){lift_capture_io_fail("image_receipt_path",EINVAL);return 0;}
 f=lift_capture_io_open(path,"w");if(!f)return 0;
 int rc=fprintf(f,"{\"build\":\"%s\",\"run\":\"%s\",\"mark\":%llu,\"time_ns\":%llu,\"sequence\":%llu,\"width\":%u,\"height\":%u,\"source_format\":\"%s_SRGB\",\"format\":\"PPM_RGB8\",\"hash_algorithm\":\"fnv1a64_rgb_payload\",\"hash\":\"%016llx\",\"image_closed\":%s}\n",lift_session_build(),lift_session_run(),(unsigned long long)mark,(unsigned long long)ns,(unsigned long long)seq,w,h,bgra?"BGRA8":"RGBA8",(unsigned long long)hash,ok?"true":"false");
 if(rc<0)lift_capture_io_report("image_receipt_write",errno);
 int closed=lift_capture_io_close(f);return ok&&rc>=0&&!closed;
}
