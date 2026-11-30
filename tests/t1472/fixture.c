#include "lift_terminal_runtime.h"
#include "lift_guest_arena.h"
#include "hle_call.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <pthread.h>
#include "import_map.h"
const char *me1_name_for(uint64_t a){(void)a;return NULL;}
const Me1Import *me1_import_by_entry(uint64_t a){(void)a;return NULL;}
uint8_t *guest;
extern int creates,starts,closes;
extern const char *lift_last_shim;
extern int lift_stop_on_placeholder;
void me1_dispatch_external_c(uint64_t,uint64_t,LiftHleCall*);
static unsigned char mem[512];
static void *one(void *v){
 uintptr_t n=(uintptr_t)v;uint64_t args[8]={0};args[7]=64;args[5]=UINT64_MAX;
 lift_terminal_hle_leave(n==1?"thread_one":"thread_two",0x1cf6700,args,n,mem,sizeof(mem));
 LiftHleCall call={0};call.result.value=UINT64_MAX;
 me1_dispatch_external_c(0xfedcba9876543200ull+n,n==1?64:UINT64_MAX,&call);assert(call.result.value==0);return NULL;
}
int main(int argc,char **argv){
 assert(argc==3);guest=mem;uint64_t origin=0xabcdef0123456789ull;memcpy(mem+64,&origin,8);
 assert(lift_terminal_init(argv[1],"125-test","t1472"));
 int mode=atoi(argv[2]);
 if(mode<3){
  int ok=lift_terminal_start_heartbeat();
  if(mode==0){assert(ok);assert(lift_terminal_start_heartbeat());usleep(1200000);lift_terminal_stop_heartbeat();assert(creates==1 && starts==1 && closes==1);lift_terminal_record("continuity",NULL,0);}
  else{assert(!ok);assert(creates==1);assert(starts==(mode==2));assert(closes==(mode==2));unsetenv("FAIL_CREATE");unsetenv("FAIL_START");assert(lift_terminal_start_heartbeat());usleep(20000);lift_terminal_stop_heartbeat();lift_terminal_record("recovered",NULL,0);}
 }else{
  /* A deliberately misleading global must not replace the per-thread snapshot. */
  lift_last_shim="other_thread_global";lift_stop_on_placeholder=(mode==4);
  if(mode==4)one((void*)1);
  else{pthread_t a,b;assert(!pthread_create(&a,NULL,one,(void*)1));assert(!pthread_create(&b,NULL,one,(void*)2));pthread_join(a,NULL);pthread_join(b,NULL);lift_terminal_record("continuity",NULL,0);}
 }
 return 0;
}
