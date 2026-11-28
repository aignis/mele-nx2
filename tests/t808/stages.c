#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include "hle_call.h"
#include "import_map.h"
#include "lift_hle_class.h"
#define CHECK(x) do{if(!(x)){fprintf(stderr,"STAGE_FAIL %d\n",__LINE__);abort();}}while(0)
uint8_t arena[65536],*guest=arena;
extern void host_shim_hit(const void*,uint64_t,LiftHleCall*);
extern unsigned lift_fast_trace_left;
static _Thread_local unsigned depth,events,broadcasts,heap_publications,vo_locks;
static _Thread_local char order[128];
static void event(char c){CHECK(events<sizeof(order));order[events++]=c;}
void lift_hle_enter(void){depth++;} void lift_hle_leave(void){CHECK(depth);depth--;}
void me1_yield(void){}
int me1_current_slot(void){return 0;}
void me1_thread_exit(uint64_t x){(void)x;abort();}
int me1_sema_delete(int x){return x==3;}
void lift_trace(const char*k,const char*n,uint64_t a,uint64_t b){(void)k;(void)n;(void)a;(void)b;}
void lift_trace_hle(const char*n,uint64_t s,const uint64_t*a,uint64_t v){(void)n;(void)s;(void)a;(void)v;}
void alias_shim(void){} void alternate_shim(void){}
typedef struct{uint64_t vaddr;uint32_t type;void(*fn)(void);const char*name;}import_slot;
const import_slot import_slots[]={{0,0,alias_shim,"slot_name"}};const unsigned import_slots_len=1;
typedef struct{const char*name;void*fn;}shim_entry;
const shim_entry shim_table[]={{"shim_name",alternate_shim}};const unsigned shim_table_len=1;
static const char*names[]={"sin","malloc","free","sceLibcMspaceMalloc","sceLibcMspaceFree","sceLibcMspaceCalloc","sceLibcMspaceRealloc","sceLibcMspaceMemalign","sceVideoOutOpen","sceVideoOutUnknown","sceGnmInsertWaitFlipDone","sceGnmUnknown","unknown","qsort","sceOther","SceVideoOutOpen"};
static const Me1Import imp={.nid="test",.resolved_name="map_name"};
const Me1Import *me1_import_by_entry(uint64_t s){return s==0x9000||s==0x9010?&imp:0;}
const char *me1_name_for(uint64_t s){if(s==0x9000)return "final_name";if(s>=0x1000&&s<0x1000+16*sizeof(names)/sizeof(*names))return names[(s-0x1000)/16];return 0;}
int lift_heap_dispatch(const char*n,const uint64_t*a,uint64_t*v){event('H');heap_publications++;if((!strcmp(n,"malloc")||!strcmp(n,"sceLibcMspaceMalloc"))&&a[0]){*v=0x1234;return 1;}return 0;}
int lift_videoout_dispatch(const char*n,const uint64_t*a,uint64_t*v){event('V');vo_locks++;if(!strcmp(n,"sceVideoOutOpen")&&a[0]){*v=0x4567;return 1;}return 0;}
#ifndef T808_NO_CLASSIFIED
int lift_videoout_dispatch_classified(const char*n,const uint64_t*a,uint64_t*v,int may){CHECK(may==lift_hle_may_videoout(n));if(may)return lift_videoout_dispatch(n,a,v);event('V');vo_locks++;return 0;}
#endif
int lift_equeue_dispatch(const char*n,const uint64_t*a,uint64_t*v){(void)n;(void)a;(void)v;event('E');broadcasts++;return 0;}
uint64_t hle_dispatch_frame(const char*n,const uint64_t*a,LiftHleResult*r){(void)r;event('B');if(!strcmp(n,"qsort")&&depth==1){LiftHleCall nested={0};host_shim_hit(alias_shim,0x1000,&nested);CHECK(nested.result.value==0x99);}if(!strcmp(n,"final_name"))return 1;if(!strcmp(n,"map_name"))return 2;if(!strcmp(n,"slot_name"))return 3;if(!strcmp(n,"shim_name"))return 4;return 0x99;}
static void invoke(unsigned i,unsigned enabled){events=broadcasts=heap_publications=vo_locks=0;LiftHleCall c={0};c.args[0]=enabled;host_shim_hit((i&1)?alias_shim:alternate_shim,0x1000+16*i,&c);CHECK(!depth&&heap_publications>=1);if((i==1||i==3)&&enabled){CHECK(c.result.value==0x1234&&events==1&&order[0]=='H');}else if(i==8&&enabled){CHECK(c.result.value==0x4567&&events==2&&!memcmp(order,"HV",2));}else if(i!=13){CHECK(c.result.value==0x99&&events==4&&!memcmp(order,"HVEB",4)&&broadcasts==1&&vo_locks==1);}else CHECK(events==8&&broadcasts==2&&!memcmp(order,"HVEBHVEB",8));}
static void *worker(void*x){(void)x;for(unsigned k=0;k<1000;k++)for(unsigned i=0;i<sizeof(names)/sizeof(*names);i++)invoke(i,k&1);return 0;}
int main(void){lift_fast_trace_left=0;{LiftHleCall c={0};c.result.value=0x1234;host_shim_hit((void*)3,0xa000,&c);CHECK(c.result.value==0&&!events&&!depth);}for(unsigned j=0;j<2;j++){LiftHleCall c={0};host_shim_hit(alias_shim,0x9000,&c);CHECK(c.result.value==1);host_shim_hit(alias_shim,0x9010,&c);CHECK(c.result.value==2);host_shim_hit(alias_shim,0x9020,&c);CHECK(c.result.value==3);host_shim_hit(alternate_shim,0x9020,&c);CHECK(c.result.value==4);events=0;}pthread_t t[4];for(unsigned i=0;i<4;i++)CHECK(!pthread_create(t+i,0,worker,0));for(unsigned i=0;i<4;i++)CHECK(!pthread_join(t[i],0));puts("STAGES_PASS calls=64000 reentry=4000 threads=4 dynamic_heap=both precedence=pass broadcasts=equal");}
