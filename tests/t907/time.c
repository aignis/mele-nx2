/* Harness only: per-logical-thread streams; never orders guest threads. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>
#include <sys/stat.h>
#include <unistd.h>
#include <stdatomic.h>
extern int me1_current_slot(void);
extern uint8_t *guest;
typedef struct {char key[512];unsigned long ordinal,children;FILE *stream;} Identity;
static Identity ids[49]={{.key="main"}};
static pthread_mutex_t mu=PTHREAD_MUTEX_INITIALIZER;
static int mode;
static const char *dir;
static void reject(const char *why,const char *api,unsigned long ordinal){
 dprintf(1,"T907_REJECT reason=%s api=%s ordinal=%lu slot=%d\n",why,api,ordinal,me1_current_slot());_exit(91);
}
__attribute__((constructor)) static void setup(void){
 const char *m=getenv("T907_MODE");if(!m)return;
 mode=!strcmp(m,"record")?1:!strcmp(m,"replay")?2:0;
 dir=getenv("T907_DIR");if(!mode||!dir)reject("config","",0);
 if(mode==1&&mkdir(dir,0700))reject("mkdir","",0);
}
static Identity *identity(void){
 int s=me1_current_slot()+1;if(s<0||s>=49||!ids[s].key[0])reject("unregistered_identity","",0);
 return &ids[s];
}
extern int __real_me1_thread_create(uint64_t,uint64_t);
int __wrap_me1_thread_create(uint64_t entry,uint64_t arg){
 if(!mode)return __real_me1_thread_create(entry,arg);
 char key[512];pthread_mutex_lock(&mu);Identity *p=identity();
 int n=snprintf(key,sizeof key,"%s.%lu-%llx",p->key,++p->children,(unsigned long long)entry);
 pthread_mutex_unlock(&mu);if(n<0||n>=sizeof key)reject("identity_limit","create",0);
 int slot=__real_me1_thread_create(entry,arg);
 if(slot>=0){pthread_mutex_lock(&mu);Identity *c=&ids[slot+1];
 if(c->stream)fclose(c->stream);memset(c,0,sizeof *c);strcpy(c->key,key);
 dprintf(1,"T907_CREATE key=%s slot=%d\n",key,slot);pthread_mutex_unlock(&mu);}
 return slot;
}
static unsigned output(const char*n,const uint64_t*a,uint64_t *addr){
 *addr=0;
 if(!strcmp(n,"sceKernelClockGettime")||!strcmp(n,"clock_gettime")){*addr=a[4];return 16;}
 if(!strcmp(n,"time")){*addr=a[5];return 8;}
 if(!strcmp(n,"sceKernelGettimeofday")||!strcmp(n,"gettimeofday")||!strcmp(n,"sceRtcGetCurrentClock")||!strcmp(n,"sceRtcGetCurrentClockLocalTime")){*addr=a[5];return 16;}
 return 0;
}
static int clockapi(const char*n){
 const char*names[]={"sceKernelGetProcessTimeCounterFrequency","sceKernelGetProcessTimeCounter","sceKernelGetProcessTime","sceKernelGetTscFrequency","sceKernelReadTsc","sceKernelGettimeofday","gettimeofday","sceKernelClockGettime","clock_gettime","time","sceRtcGetCurrentClock","sceRtcGetCurrentClockLocalTime",0};
 for(int i=0;names[i];i++)if(!strcmp(n,names[i]))return 1;return 0;
}
typedef struct {uint64_t ordinal,ret,selector;unsigned size;char api[80];unsigned char bytes[16];} Record;
static uint64_t transfer(const char*n,const uint64_t*a,uint64_t ret,int replay){
 uint64_t addr;unsigned size=output(n,a,&addr);
 if(!addr)size=0;
 if(size&&(addr>3584ull*1024*1024-size))reject("output_range",n,0);
 Identity *id=identity();Record row={0};unsigned long ordinal=++id->ordinal;
 if(!id->stream){char path[1024];snprintf(path,sizeof path,"%s/%s.bin",dir,id->key);
 id->stream=fopen(path,mode==1?"wx":"rb");if(!id->stream)reject("stream_missing",n,ordinal);}
 uint64_t selector=(!strcmp(n,"clock_gettime")||!strcmp(n,"sceKernelClockGettime"))?a[5]:0;
 if(replay){
 if(fread(&row,sizeof row,1,id->stream)!=1)reject("unexpected_ordinal",n,ordinal);
 if(row.ordinal!=ordinal||strcmp(row.api,n)||row.size!=size||row.selector!=selector){dprintf(1,"T907_EXPECTED key=%s api=%s ordinal=%llu size=%u selector=%llu actual_size=%u actual_selector=%llu\n",id->key,row.api,(unsigned long long)row.ordinal,row.size,(unsigned long long)row.selector,size,(unsigned long long)selector);reject("api_ordinal_shape",n,ordinal);}
 if(size)memcpy(guest+addr,row.bytes,size);ret=row.ret;
 }else{
 row.ordinal=ordinal;row.ret=ret;row.size=size;row.selector=selector;snprintf(row.api,sizeof row.api,"%s",n);
 if(size)memcpy(row.bytes,guest+addr,size);
 if(fwrite(&row,sizeof row,1,id->stream)!=1||fflush(id->stream))reject("write",n,ordinal);
 }
 dprintf(1,"T907_TIME key=%s ordinal=%lu api=%s ret=%llu bytes=%u\n",id->key,ordinal,n,(unsigned long long)ret,size);
 return ret;
}
int t907_replay(const char*n,const uint64_t*a,uint64_t *ret){
 if(!mode||!clockapi(n)||((!strcmp(n,"clock_gettime")||!strcmp(n,"sceKernelClockGettime"))&&(a[5]==2||a[5]==3||a[5]==15)))return 0;
 if(mode==2){*ret=transfer(n,a,0,1);return 1;}return 0;
}
uint64_t t907_record(const char*n,const uint64_t*a,uint64_t ret){
 if((!strcmp(n,"clock_gettime")||!strcmp(n,"sceKernelClockGettime"))&&(a[5]==2||a[5]==3||a[5]==15))return ret;
 return mode==1&&clockapi(n)?transfer(n,a,ret,0):ret;
}
extern uint64_t __real_lift_fast_timecounter(uint8_t*,uint64_t,uint64_t,uint64_t);
uint64_t __wrap_lift_fast_timecounter(uint8_t*g,uint64_t a,uint64_t b,uint64_t c){
 /* Preserve host-time yielding/accounting in the real fast helper. */
 uint64_t ret=__real_lift_fast_timecounter(g,a,b,c),args[12]={0};
 if(mode)ret=transfer("sceKernelGetProcessTimeCounter",args,ret,mode==2);return ret;
}

/* Passive bounded evidence; snapshots do not claim an atomic shared-state view. */
void t911_observe(const char*n,const uint64_t*a,uint64_t ret,int after){
 if(!mode||!getenv("T911_OBSERVE"))return;
 int guard=!strcmp(n,"__cxa_guard_acquire")||!strcmp(n,"__cxa_guard_release")||!strcmp(n,"__cxa_guard_abort");
 Identity *id=identity();
 if(!guard&&(!clockapi(n)||id->ordinal>16))return;
 static _Atomic unsigned count;unsigned seq=atomic_fetch_add(&count,1)+1;
 if(seq>16384){if(seq==16385)dprintf(1,"T911_LIMIT max=16384\n");return;}
 uint64_t pc=0,gstate=0,sp=a[7],addr=guard?a[5]:0;
 int pc_ok=sp&&sp<=3584ull*1024*1024-8;
 int guard_ok=addr&&addr<=3584ull*1024*1024-8;
 if(pc_ok)memcpy(&pc,guest+sp,8);
 if(guard_ok)for(unsigned j=0;j<8;j++)gstate|=(uint64_t)__atomic_load_n(guest+addr+j,__ATOMIC_RELAXED)<<(8*j);
 dprintf(1,"T911_OBS seq=%u key=%s slot=%d phase=%s api=%s time_ordinal=%lu sp=%llx pc_ok=%d guest_ret=%llx guard=%llx guard_ok=%d state=%llx ret=%llu\n",
 seq,id->key,me1_current_slot(),after?"after":"before",n,id->ordinal,
 (unsigned long long)sp,pc_ok,(unsigned long long)pc,(unsigned long long)addr,guard_ok,
 (unsigned long long)gstate,(unsigned long long)ret);
}
