#define _GNU_SOURCE
#include "cases.h"
#include "lift_hle_io.h"
#include "lift_sync.h"
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
static T50Case current;static uint8_t *arena;static unsigned calls,released;
static _Thread_local int live;static int ordered;
static atomic_uint waiting,allow,second_done,second_prepared,order_releases;
static int ime_order;static atomic_uint query_done,query_waiting,expect_open;static _Thread_local int query_role;
extern int __real_pthread_mutex_lock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){CHECK(!live);return __real_pthread_mutex_lock(m);}
extern int __real_pthread_cond_wait(pthread_cond_t*,pthread_mutex_t*);
int __wrap_pthread_cond_wait(pthread_cond_t*c,pthread_mutex_t*m){if(ordered)atomic_store(&second_prepared,1);if(query_role)atomic_store(&query_waiting,1);return __real_pthread_cond_wait(c,m);}
uint64_t lift_vc_memory_write_acquire(uint64_t address,uint64_t size){
 CHECK(!live&&!lift_sync_depth);unsigned n=++calls;
 if(!ordered){CHECK(address==current.address&&size==current.size);}
 else{CHECK(address==(ime_order&&n==2?4092:4090)&&size==(ime_order?(n==1?8:16):(n==1?28:8)));if(n==1){atomic_store(&waiting,1);while(!atomic_load(&allow))sched_yield();}}
 live=1;return n;
}
void lift_vc_memory_write_release(uint64_t token){
 CHECK(live&&!lift_sync_depth&&token==calls);live=0;released++;
 if(!ordered)CHECK(!memcmp(arena+current.address,current.expected,current.size));
 else{if(ime_order){if(token==1)CHECK(!memcmp(arena+4090,current.expected,8));else for(unsigned j=0;j<16;j++)CHECK(arena[4092+j]==0);}
 else if(token==1){float f=0;memcpy(&f,arena+4090,4);CHECK(f==1.0f);}else{uint32_t user=0;memcpy(&user,arena+4094,4);CHECK(user==0x10000001);}atomic_fetch_add(&order_releases,1);}
}
extern int __real_me1_swkbd_open(const uint16_t*,uint32_t);
int __wrap_me1_swkbd_open(const uint16_t *text,uint32_t max){
 if(atomic_exchange(&expect_open,0))CHECK(max>=3&&text[0]=='A'&&text[1]=='B'&&text[2]=='C'&&text[3]==0);
 return __real_me1_swkbd_open(text,max);
}
static void*reinit(void*p){(void)p;uint64_t a[38]={0};CHECK(t50_call("sceImeDialogTerm",arena,a)==0);a[5]=0x20000;CHECK(t50_call("sceImeDialogInit",arena,a)==0);atomic_store(&second_done,1);return 0;}
static void*first(void*p){(void)p;if(ime_order){CHECK(t50_call(current.name,arena,current.args)==2);return 0;}uint64_t a[38]={0};a[5]=1;a[4]=4090;CHECK(t50_call("scePadGetControllerInformation",arena,a)==0);return 0;}
static void*second(void*p){(void)p;uint64_t a[38]={0};a[5]=ime_order?4092:4090;CHECK(t50_call(ime_order?"sceImeDialogGetResult":"sceUserServiceGetEvent",arena,a)==0);atomic_store(&second_done,1);return 0;}
static void*query(void*p){(void)p;query_role=1;uint64_t a[38]={0};a[5]=4090;uint64_t want=ime_order?2:ME1_USER_ERROR_NO_EVENT;
 CHECK(t50_call(ime_order?"sceImeDialogGetStatus":"sceUserServiceGetEvent",arena,a)==want);atomic_store(&query_done,1);return 0;}
int main(void){
 arena=mmap(0,0x100000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(arena!=MAP_FAILED);
 const char*ids[]={"controller","initial","event","users","name1","name4","name","color","audio-state","audio-time","ime-empty","ime","ime-max","result","locale"};
 for(unsigned i=0;i<sizeof ids/sizeof ids[0];i++){
  t50_prepare(ids[i],arena,4090,&current);memset(arena+current.address-16,0xa5,current.size+32);calls=released=0;
  CHECK(t50_call(current.name,arena,current.args)==current.ret);CHECK(calls==1&&released==1);
  CHECK(!memcmp(arena+current.address,current.expected,current.size));for(unsigned j=0;j<16;j++)CHECK(arena[current.address-16+j]==0xa5&&arena[current.address+current.size+j]==0xa5);
  if(!strcmp(ids[i],"event")){CHECK(t50_call(current.name,arena,current.args)==ME1_USER_ERROR_NO_EVENT);CHECK(calls==1);}
  printf("ROUTE %s address=%llx size=%zu ret=%llx PASS\n",ids[i],(unsigned long long)current.address,current.size,(unsigned long long)current.ret);
 }
 /* Every output branch rejects its original invalid span without reserving/writing. */
 for(unsigned i=0;i<sizeof ids/sizeof ids[0];i++){
  t50_prepare(ids[i],arena,4090,&current);memset(arena+current.address,0xa5,current.size);calls=released=0;
  uint64_t a[38];memcpy(a,current.args,sizeof a);uint64_t ret=0,size=0x100000000ULL,want=0;
  if(!strcmp(ids[i],"locale")){size=current.address+255;want=0;}
  else if(!strncmp(ids[i],"ime",3)){size=current.address+4097;want=2;}
  else if(!strcmp(ids[i],"controller")){a[4]=UINT64_MAX;want=ME1_PAD_ERROR_INVALID_ARG;}
  else if(!strncmp(ids[i],"audio",5)){a[4]=UINT64_MAX;want=ME1_AUDIO_ERROR_INVALID_POINTER;}
  else if(!strcmp(ids[i],"result")){a[5]=UINT64_MAX;want=0x80bc0031u;}
  else{a[(!strncmp(ids[i],"name",4)||!strcmp(ids[i],"color"))?4:5]=UINT64_MAX;want=ME1_USER_ERROR_INVALID_ARGUMENT;}
  CHECK(me1_io_hle(current.name,a,arena,size,&ret)==1&&ret==want);CHECK(!calls&&!released);
  for(size_t j=0;j<current.size;j++)CHECK(arena[current.address+j]==0xa5);
  if(!strcmp(ids[i],"event")){CHECK(t50_call(current.name,arena,current.args)==0);CHECK(calls==1);}
 }
 /* Original validation uses the requested capacity, not the shorter actual name. */
 t50_prepare("name",arena,4090,&current);calls=released=0;uint64_t a[38];memcpy(a,current.args,sizeof a);a[3]=UINT64_MAX;CHECK(t50_call(current.name,arena,a)==ME1_USER_ERROR_INVALID_ARGUMENT);CHECK(!calls);
 t50_prepare("controller",arena,4090,&current);calls=released=0;memcpy(a,current.args,sizeof a);a[5]=2;a[4]=UINT64_MAX;CHECK(t50_call(current.name,arena,a)==ME1_PAD_ERROR_INVALID_HANDLE);CHECK(!calls);
 /* Two families, two lengths, same address: commit in IO4 preparation order. */
 t50_prepare("event",arena,4090,&current);ordered=1;calls=released=0;pthread_t x,y;CHECK(!pthread_create(&x,0,first,0));while(!atomic_load(&waiting))sched_yield();
 me1_io_set_strict(0);CHECK(!pthread_create(&y,0,second,0));
 /* Event is consumed during preparation even while its output is waiting. */
 while(!atomic_load(&second_prepared))sched_yield();CHECK(calls==1&&!atomic_load(&second_done));
 pthread_t z;CHECK(!pthread_create(&z,0,query,0));while(!atomic_load(&query_done)&&!atomic_load(&query_waiting))sched_yield();CHECK(atomic_load(&query_waiting)&&!atomic_load(&query_done)&&calls==1);
 atomic_store(&allow,1);CHECK(!pthread_join(x,0));CHECK(!pthread_join(y,0));CHECK(!pthread_join(z,0));CHECK(calls==2&&released==2&&atomic_load(&order_releases)==2&&atomic_load(&query_done));
 /* IME text and result use different, overlapping output ranges across calls. */
 ordered=0;t50_prepare("ime",arena,4090,&current);ime_order=ordered=1;calls=released=0;
 atomic_store(&query_waiting,0);atomic_store(&query_done,0);atomic_store(&waiting,0);atomic_store(&allow,0);atomic_store(&second_done,0);atomic_store(&second_prepared,0);atomic_store(&order_releases,0);
 CHECK(!pthread_create(&x,0,first,0));while(!atomic_load(&waiting))sched_yield();CHECK(!pthread_create(&y,0,second,0));while(!atomic_load(&second_prepared))sched_yield();CHECK(calls==1&&!atomic_load(&second_done));CHECK(!pthread_create(&z,0,query,0));while(!atomic_load(&query_done)&&!atomic_load(&query_waiting))sched_yield();CHECK(atomic_load(&query_waiting)&&!atomic_load(&query_done));atomic_store(&allow,1);CHECK(!pthread_join(x,0));CHECK(!pthread_join(y,0));CHECK(!pthread_join(z,0));CHECK(atomic_load(&query_done)&&calls==2&&released==2&&arena[4090]=='A'&&arena[4091]==0);
 /* A following Term/Init must read the newly published text, not the old buffer. */
 ordered=0;t50_prepare("ime",arena,4090,&current);memset(arena+4090,0xa5,32);ime_order=ordered=1;calls=released=0;
 atomic_store(&waiting,0);atomic_store(&allow,0);atomic_store(&second_done,0);atomic_store(&second_prepared,0);atomic_store(&order_releases,0);
 CHECK(!pthread_create(&x,0,first,0));while(!atomic_load(&waiting))sched_yield();atomic_store(&expect_open,1);CHECK(!pthread_create(&y,0,reinit,0));while(!atomic_load(&second_prepared))sched_yield();CHECK(!atomic_load(&second_done));atomic_store(&allow,1);CHECK(!pthread_join(x,0));CHECK(!pthread_join(y,0));CHECK(calls==1&&released==1&&!atomic_load(&expect_open));
 puts("IO_PUBLICATION_PASS all_routes exact_ranges returns event_consumption variable_max whole_multi_field FIFO unlocked_provider no_mutex_under_lease");
}
