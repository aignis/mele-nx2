// Thor-only diagnostic; activation-owned frame, main native thread only.
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <time.h>
#include <string.h>
struct Frame {uint64_t key,wall,cpu,route,active,pad;};
struct Row {uint64_t key,name,n[3],wall[3],cpu[3];};
struct Row t2819_rows[8192];
uint64_t t2819_overflow,t2819_completed,t2819_frequency;
static _Thread_local int main_thread;
static int enabled;
extern const char *me1_name_for(uint64_t);
static uint64_t ticks(void){uint64_t x;__asm__ volatile("mrs %0,cntvct_el0":"=r"(x));return x;}
static uint64_t cpu(void){struct timespec t;clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
__attribute__((constructor)) static void init(void){main_thread=1;const char *v=getenv("ME1_BRIDGE_DIAG");enabled=v&&!strcmp(v,"1");__asm__ volatile("mrs %0,cntfrq_el0":"=r"(t2819_frequency));fprintf(stderr,"T2819_DIAG enabled=%d main_only=1 frequency=%llu frame_owned=1\n",enabled,(unsigned long long)t2819_frequency);}
void t2819_probe(unsigned event,uint64_t key,struct Frame *f){
 if(event==1){f->active=enabled&&main_thread;if(!f->active)return;f->key=key;f->route=1;f->cpu=cpu();f->wall=ticks();return;}
 if(!f->active)return;
 if(event==2){f->route=0;return;}if(event==3){f->route=2;return;}
 uint64_t wall=ticks()-f->wall,ns=cpu()-f->cpu;
 unsigned h=(f->key>>4)&8191;
 for(unsigned i=0;i<8192;i++,h=(h+1)&8191){struct Row *r=t2819_rows+h;if(!r->key||r->key==f->key){if(!r->key){r->key=f->key;r->name=(uintptr_t)me1_name_for(f->key);}r->n[f->route]++;r->wall[f->route]+=wall;r->cpu[f->route]+=ns;t2819_completed++;return;}}
 t2819_overflow++;
}
