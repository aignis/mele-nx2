#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <sys/syscall.h>
#include <unistd.h>
#include <time.h>
#define N 1024
struct event {uint64_t seq,ns,tid,slot,gen,object,pc,value,hits;};
static struct event events[N][7];
static unsigned used;
static uint64_t seq,overflow;
static pthread_mutex_t lock=PTHREAD_MUTEX_INITIALIZER;
static _Thread_local uint64_t slot=~0ull,gen,arg,last;
void t2466_event(uint64_t kind,uint64_t object,uint64_t pc,uint64_t value){
 if(kind>=7)return;
 if(!object)object=last?last:arg;
 pthread_mutex_lock(&lock);
 unsigned i;for(i=0;i<used;i++){struct event *e=events[i];if(e[0].tid==(uint64_t)syscall(SYS_gettid)&&e[0].slot==slot&&e[0].gen==gen&&e[0].object==object)break;}
 if(i==N){overflow++;pthread_mutex_unlock(&lock);return;}
 if(i==used){used++;for(unsigned k=0;k<7;k++){events[i][k].tid=syscall(SYS_gettid);events[i][k].slot=slot;events[i][k].gen=gen;events[i][k].object=object;}}
 struct event *e=&events[i][kind];struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);
 e->seq=++seq;e->ns=(uint64_t)t.tv_sec*1000000000+t.tv_nsec;e->pc=pc;e->value=value;e->hits++;
 if(kind==1||kind==2||kind==3)last=object;
 pthread_mutex_unlock(&lock);
}
void t2466_context(uint64_t s,uint64_t g,uint64_t a){slot=s;gen=g;arg=a;last=0;t2466_event(0,a,0,0);}
void t2466_target(uint64_t kind,uint64_t s,uint64_t g,uint64_t a,uint64_t value){
 uint64_t os=slot,og=gen,oa=arg,ol=last;slot=s;gen=g;arg=a;last=0;t2466_event(kind,a,0,value);slot=os;gen=og;arg=oa;last=ol;
}
void t2466_dump(void){
 const char *path=getenv("ME1_AUDIO_TERMINAL");if(!path)return;
 pthread_mutex_lock(&lock);FILE*f=fopen(path,"w");if(f){
 for(unsigned i=0;i<used;i++)for(unsigned k=0;k<7;k++){struct event *e=&events[i][k];if(e->hits)fprintf(f,"{\"kind\":%u,\"seq\":%llu,\"ns\":%llu,\"tid\":%llu,\"slot\":%llu,\"generation\":%llu,\"object\":%llu,\"pc\":%llu,\"value\":%llu,\"hits\":%llu}\n",k,e->seq,e->ns,e->tid,e->slot,e->gen,e->object,e->pc,e->value,e->hits);}
 fprintf(f,"{\"identities\":%u,\"overflow\":%llu,\"sequence\":%llu}\n",used,overflow,seq);fclose(f);}
 pthread_mutex_unlock(&lock);
}
__attribute__((destructor))static void finish(void){t2466_dump();}
