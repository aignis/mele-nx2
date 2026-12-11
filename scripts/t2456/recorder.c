#define _GNU_SOURCE
#include <stdatomic.h>
#include <stdint.h>
#include <unistd.h>
#include <sys/syscall.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#define CAP 65536
static const unsigned pcs[11]={0x5eb741,0x5eb7c7,0x5eb8f2,0x5eba9e,0x5ebb05,0x5ebb56,0x5eb948,0x5ebae6,0x5eb890,0x5eb8de,0x5ebb1a};
struct rec {uint64_t object,ea,value,ns,tid,width;_Atomic unsigned ready;};
static struct rec rows[CAP];
static _Atomic uint64_t count,hits[11],lost;
static unsigned indices[CAP];
void t2456_audio_record(uint64_t site,uint64_t object,uint64_t ea,uint64_t value,uint64_t width){
 if(site>=11){atomic_fetch_add(&lost,1);return;}
 atomic_fetch_add_explicit(&hits[site],1,memory_order_relaxed);
 uint64_t n=atomic_fetch_add_explicit(&count,1,memory_order_relaxed);
 if(n>=CAP){atomic_fetch_add_explicit(&lost,1,memory_order_relaxed);return;}
 struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);
 rows[n].object=object;rows[n].ea=ea;rows[n].value=value;rows[n].ns=(uint64_t)t.tv_sec*1000000000+t.tv_nsec;rows[n].tid=syscall(SYS_gettid);rows[n].width=width;indices[n]=site;
 atomic_store_explicit(&rows[n].ready,1,memory_order_release);
}
void t2456_audio_dump(void){
 const char *path=getenv("ME1_AUDIO_TRACE");if(!path)return;FILE*f=fopen(path,"wx");if(!f)return;
 uint64_t n=atomic_load(&count),pending=0;if(n>CAP)n=CAP;
 for(uint64_t i=0;i<n;i++){struct rec*r=&rows[i];if(!atomic_load_explicit(&r->ready,memory_order_acquire)){pending++;continue;}
 fprintf(f,"{\"pc\":%u,\"tid\":%llu,\"time\":%llu,\"object\":%llu,\"ea\":%llu,\"value\":%llu,\"width\":%llu}\n",pcs[indices[i]],(unsigned long long)r->tid,(unsigned long long)r->ns,(unsigned long long)r->object,(unsigned long long)r->ea,(unsigned long long)r->value,(unsigned long long)r->width);}
 fprintf(f,"{\"lost\":%llu,\"pending\":%llu,\"hits\":[",(unsigned long long)atomic_load(&lost),(unsigned long long)pending);
 for(int i=0;i<11;i++)fprintf(f,"%s%llu",i?",":"",(unsigned long long)atomic_load(&hits[i]));fputs("]}\n",f);fclose(f);
}
__attribute__((destructor)) static void finish(void){t2456_audio_dump();}
