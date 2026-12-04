#include "lift_capture_exit.c"
#include <assert.h>
#include <string.h>
#include <pthread.h>
#include <stdint.h>
#include <stdlib.h>
static uint64_t gen=7;static unsigned finalized_count;
uint64_t lift_capture_reserved_generation(void){return gen;}
void lift_capture_exit_finalize(void){++finalized_count;}
const char*lift_session_build(void){return "11111111111111111111111111111111";}
const char*lift_session_run(void){return "22222222222222222222222222222222";}
int lift_session_path(char*p,size_t n,const char*name){snprintf(p,n,"%s",name);return 1;}
static void counts(unsigned n){assert(atomic_load(&expected)==3&&atomic_load(&started)==n&&atomic_load(&finished)==n&&atomic_load(&opened)==0);}
static unsigned char pixels[4]={1,2,3,255};
static void* save(void*p){(void)p;lift_capture_image_save(pixels,1,1,0,123,456,8);return 0;}
static void* expire(void*p){(void)p;lift_capture_exit_poll(10100);return 0;}
static void* claim_and_save(void*p){(void)p;uint64_t mark;if(lift_capture_image_claim(&mark))lift_capture_image_save(pixels,1,1,0,mark,456,8);return 0;}
int main(int argc,char**argv){assert(argc==2);assert(lift_capture_exit_begin(1));assert(lift_capture_image_arm(123));assert(!lift_capture_image_arm(124));FILE*f=lift_capture_io_open("base","wx");assert(f);assert(!lift_capture_io_close(f));counts(1);lift_capture_image_ready();
 uint64_t mark=0;
 if(!strcmp(argv[1],"claim-race")){
  assert(!lift_capture_exit_poll(100));pthread_t a,b;assert(!pthread_create(&a,0,expire,0));assert(!pthread_create(&b,0,claim_and_save,0));pthread_join(a,0);pthread_join(b,0);counts(3);assert(lift_capture_exit_closed());lift_capture_exit_poll(20000);assert(lift_capture_exit_poll(25000));
 }else if(!strcmp(argv[1],"absent")||!strcmp(argv[1],"late")){
  assert(!lift_capture_exit_poll(100));assert(!lift_capture_exit_poll(10099));counts(1);assert(!lift_capture_exit_poll(10100));counts(3);assert(lift_capture_exit_closed());assert(lift_capture_exit_error()==ETIMEDOUT);assert(!strcmp(lift_capture_exit_error_stage(),"image_presentation_timeout"));
  if(!strcmp(argv[1],"late")){assert(!lift_capture_image_claim(&mark));assert(!lift_capture_image_save((void*)1,1,1,0,123,456,8));lift_capture_image_fail("late_callback",EIO);lift_capture_image_ready();}
  assert(!lift_capture_exit_poll(15099));assert(lift_capture_exit_poll(15100));
 }else{
  assert(lift_capture_image_claim(&mark)&&mark==123);assert(!lift_capture_exit_poll(100));assert(!lift_capture_exit_poll(100000));counts(1);assert(!finalized_count); // claimed resources not retired
  assert(!lift_capture_image_save((void*)1,1,1,0,124,456,8));gen=8;assert(!lift_capture_image_save((void*)1,1,1,0,123,456,8));gen=7;
  if(!strcmp(argv[1],"failure")){lift_capture_image_fail("gpu_failure",EIO);lift_capture_image_fail("gpu_failure_again",EIO);}
  else if(!strcmp(argv[1],"race")){pthread_t a,b;assert(!pthread_create(&a,0,save,0));assert(!pthread_create(&b,0,save,0));pthread_join(a,0);pthread_join(b,0);}
  else{assert(lift_capture_image_save(pixels,1,1,0,mark,456,8));assert(!lift_capture_image_save((void*)1,1,1,0,mark,456,8));}
  counts(3);assert(!lift_capture_exit_poll(100001));lift_capture_exit_presented(100001);assert(lift_capture_exit_poll(102001));
 }
 assert(finalized_count==1);assert(lift_capture_exit_poll(200000));counts(3);assert(finalized_count==1);printf("PASS %s expected=3 started=3 finished=3 opened=0 finalized=1\n",argv[1]);
}
