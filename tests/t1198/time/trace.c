/* Host-only temporal observer. No scheduling or guest-response changes. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <stdatomic.h>
#include <time.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/mman.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <pthread.h>
#include <errno.h>
#define CAP 2097152ull
/* Each thread owns one mmap. Header and event commit are release-published.
   On external termination, header count bounds complete records; a final event
   still in progress is explicitly excluded. No atexit dependency. */
typedef struct {uint64_t w,c,we,ce,kind,obj,value,slot,f[4],extra[3],commit;} Event;
_Static_assert(sizeof(Event)==128,"wire event");
static _Thread_local uint64_t *header;
static _Thread_local Event *events;
static _Thread_local unsigned busy;
static int enabled;
extern int me1_current_slot(void);
static uint64_t stamp(int clock){struct timespec t;if(clock_gettime(clock,&t))return 0;return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
static void init_thread(void){
 char path[96];long tid=syscall(SYS_gettid);snprintf(path,sizeof path,"time-%ld.bin",tid);
 int fd=open(path,O_CREAT|O_EXCL|O_RDWR,0600);if(fd<0)return;
 size_t n=128+CAP*sizeof(Event);if(ftruncate(fd,n)){close(fd);return;}
 void *p=mmap(0,n,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);close(fd);if(p==MAP_FAILED)return;
 header=p;events=(Event*)(header+16);header[0]=0x3131393854494d45ull;header[1]=3;header[2]=CAP;header[3]=tid;header[4]=me1_current_slot();header[7]=stamp(CLOCK_MONOTONIC);
}
static void fields(uint64_t obj,Event *e){
 extern unsigned char *guest;unsigned offsets[]={0xa8,0xac,0xb4,0xd0};
 for(unsigned i=0;i<4;i++){uint32_t v=0;uint64_t a=obj+offsets[i];if(a>=obj&&a<3584ull*1024*1024-4){struct iovec l={&v,4},r={guest+a,4};if(syscall(SYS_process_vm_readv,getpid(),&l,1,&r,1,0)==4){e->f[i]=v;e->extra[0]|=1ull<<i;}}}
}
/* kinds: 1 loop attempt; 2 predicate return; 3 ready edge; 4 HLE enter;
  5 HLE leave; 6 sync enter; 7 sync leave; 8 guest checkpoint; 9 flip;
  10 function exit; 11 function enter. Object and guest RSP identify reentry. */
static _Thread_local struct {uint64_t obj,sp;unsigned long long zero,positive;} ep[64];
static _Thread_local uint64_t totals_w[6],totals_c[6],previous_w,previous_c,last_dump;
static _Thread_local unsigned scopes[256],depth,known,active;
static unsigned cat(void){if(depth)return scopes[depth-1]==6?3:1;if(active)return 2;return known?0:5;}
static void account(uint64_t w,uint64_t c,unsigned category){
 if(previous_w&&w>=previous_w&&c>=previous_c){uint64_t wall=w-previous_w,cpu=c-previous_c;totals_c[category]+=cpu;if(cpu>wall&&header)header[13]+=cpu-wall;totals_w[category]+=cpu<wall?cpu:wall;totals_w[3]+=wall>cpu?wall-cpu:0;}
 previous_w=w;previous_c=c;
}
static void append(unsigned kind,uint64_t obj,uint64_t value,uint64_t stack,int read,uint64_t w,uint64_t c){
 uint64_t n=header[5];if(n>=CAP){header[8]++;return;}Event *e=events+n;
 e->w=w;e->c=c;e->kind=kind;e->obj=obj;e->value=value;e->slot=me1_current_slot();e->extra[1]=stack;
 if(read)fields(obj,e);
 if(kind==20)e->f[0]=totals_c[obj];
 if(kind==2){for(unsigned i=0;i<64;i++)if(ep[i].obj==obj&&ep[i].sp==stack){e->f[0]=ep[i].zero;e->f[1]=ep[i].positive;break;}}
 e->ce=c;e->we=w;atomic_store_explicit((_Atomic uint64_t*)&e->commit,n+1,memory_order_release);atomic_store_explicit((_Atomic uint64_t*)&header[5],n+1,memory_order_release);
}
static void record(unsigned kind,uint64_t obj,uint64_t value,uint64_t stack,int read){
 if(!enabled)return;
 int saved_errno=errno;
 if(busy){if(header)header[6]++;return;}busy=1;
 uint64_t w=stamp(CLOCK_MONOTONIC),c=stamp(CLOCK_THREAD_CPUTIME_ID);
 if(!header)init_thread();
 if(!header){busy=0;errno=saved_errno;return;}
 account(w,c,cat());
 if(kind==8||kind==11||kind==1)known=1;
 if(kind==4||kind==6){if(depth<256)scopes[depth++]=kind;else header[10]++;}
 if(kind==5||kind==7){if(depth&&scopes[depth-1]==(kind==5?4:6))depth--;else header[11]++;}
 unsigned eidx=64;for(unsigned i=0;i<64;i++)if(ep[i].obj==obj&&ep[i].sp==stack){eidx=i;break;}
 int emit=kind!=4&&kind!=5&&kind!=6&&kind!=7;
 if(kind==1){if(eidx<64)emit=0;else{for(eidx=0;eidx<64&&ep[eidx].sp;eidx++);if(eidx<64){ep[eidx].obj=obj;ep[eidx].sp=stack;ep[eidx].zero=ep[eidx].positive=0;active++;read=1;}else header[9]++;}}
 if(kind==2){emit=0;if(eidx<64){if(value)ep[eidx].positive++;else ep[eidx].zero++;}else header[12]++;}
 if(kind==3&&eidx<64){append(2,obj,value,stack,0,w,c);ep[eidx].obj=ep[eidx].sp=0;if(active)active--;}
 if(emit)append(kind,obj,value,stack,read,w,c);
 if(w-last_dump>=10000000||kind==9){for(unsigned i=0;i<6;i++)append(20,i,totals_w[i],0,0,w,c);last_dump=w;}
 uint64_t we=stamp(CLOCK_MONOTONIC),ce=stamp(CLOCK_THREAD_CPUTIME_ID);account(we,ce,4);header[14]=we;header[15]=ce;busy=0;errno=saved_errno;
}
void time_hook(uint64_t *regs,unsigned kind){
 static _Thread_local uint64_t keys[64],objects[64];
 uint64_t obj=regs[kind==11?24:20],stack=regs[26];int read=kind==3||kind==11;
 if(kind==1){unsigned i;for(i=0;i<64;i++)if(keys[i]==stack&&objects[i]==obj)break;
 if(i==64){for(i=0;i<64&&keys[i];i++);if(i<64){keys[i]=stack;objects[i]=obj;read=1;}else if(header)header[9]++;}}
 if(kind==3)for(unsigned i=0;i<64;i++)if(keys[i]==stack&&objects[i]==obj){keys[i]=objects[i]=0;break;}
 record(kind,obj,(uint32_t)regs[19],stack,read);
}
extern uint64_t base_hle(const char*,const uint64_t*,void*);
uint64_t __wrap_hle_dispatch_frame(const char*n,const uint64_t*a,void*r){
 /* Names identify covered synchronization, all other HLE remains separate. */
 int sync=n&&(strstr(n,"Wait")||strstr(n,"Sleep")||strstr(n,"Mutex")||strstr(n,"Cond")||strstr(n,"Semaphore")||strstr(n,"Rwlock"));
 record(sync?6:4,0,0,0,0);uint64_t v=base_hle(n,a,r);record(sync?7:5,0,0,0,0);return v;
}
extern int base_lock(pthread_mutex_t*),base_unlock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){record(6,(uint64_t)m,0,0,0);int v=base_lock(m);record(7,(uint64_t)m,0,0,0);return v;}
int __wrap_pthread_mutex_unlock(pthread_mutex_t*m){record(6,(uint64_t)m,0,0,0);int v=base_unlock(m);record(7,(uint64_t)m,0,0,0);return v;}
extern uint64_t base_diag(uint64_t);
uint64_t __wrap_me1_diag_block(uint64_t pc){static _Thread_local int first;if(!first){first=1;record(8,0,pc,0,0);}return base_diag(pc);}
extern void base_flip(uint64_t);
void t899_flip(uint64_t f){record(9,0,f,0,0);base_flip(f);}
extern int base_gnm(const char*,const uint64_t*,uint64_t*);
int __wrap_me1_gnm_dispatch(const char*n,const uint64_t*a,uint64_t*r){
 int submit=n&&!strncmp(n,"sceGnmSubmit",12);if(submit)record(12,0,0,0,0);
 int v=base_gnm(n,a,r);if(submit)record(13,0,*r,0,0);return v;
}
extern int __real_main(int,char**);
int __wrap_main(int n,char**v){const char*s=getenv("HOST_POLL_TIME");enabled=s&&!strcmp(s,"1");printf("HOST_POLL_TIME enabled=%d schema=3 clock=monotonic cpu=thread windows=flip30_to_150,flip150_plus_30s cap=%llu\n",enabled,(unsigned long long)CAP);return __real_main(n,v);}
