
#include <pthread.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <assert.h>
extern void b2_test_publish(uint64_t,uintptr_t);
extern uint64_t b2_test_read(uint64_t);
extern void target_a(void),target_b(void);
unsigned lift_fast_diag_block,recomp_sample_enabled;
_Thread_local unsigned lift_quota_left=0xffffffffu;
static _Atomic int start,done;
static _Atomic uint64_t hits;
static uint64_t keys[2];
static void *writer(void *p){uintptr_t id=(uintptr_t)p;while(!atomic_load(&start)){};for(unsigned i=0;i<200000;i++){unsigned k=(i+id)&1;b2_test_publish(keys[k],(uintptr_t)(k?target_b:target_a));}atomic_fetch_add(&done,1);return 0;}
static void *reader(void *p){uint64_t n=0,h=0;while(!atomic_load(&start)){};while(atomic_load(&done)<2){unsigned k=(n++)&1;uint64_t v=b2_test_read(keys[k]);assert(!v||v==(k?0x2222:0x1111));h+=!!v;}atomic_fetch_add(&hits,h);return 0;}
int main(){keys[0]=0x1000;keys[1]=keys[0]+1;while(((keys[0]^(keys[0]>>12))&4095)!=((keys[1]^(keys[1]>>12))&4095))keys[1]++;
 pthread_t t[4];for(uintptr_t i=0;i<2;i++)assert(!pthread_create(t+i,0,writer,(void*)i));for(int i=2;i<4;i++)assert(!pthread_create(t+i,0,reader,0));atomic_store(&start,1);for(int i=0;i<4;i++)assert(!pthread_join(t[i],0));assert(hits>0);printf("ACTUAL_ARM_MACROS PASS writers=2 readers=2 attempts=400000 hits=%llu broken=0\n",(unsigned long long)hits);}
