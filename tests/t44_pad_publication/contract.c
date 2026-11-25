#define _GNU_SOURCE
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>
#include <signal.h>
#include <unistd.h>
#include "lift_hle_io.h"
#include "lift_sync.h"
static uint8_t guest[8192];
static atomic_uint samples,acquires,releases,first_waiting,allow_first,second_done;
static unsigned observed[8];
static _Thread_local int live;
static int failure;
#define CHECK(x) do{if(!(x)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
extern int __real_pthread_mutex_lock(pthread_mutex_t*);
int __wrap_pthread_mutex_lock(pthread_mutex_t*m){CHECK(!live);return __real_pthread_mutex_lock(m);}
uint64_t lift_vc_memory_write_acquire(uint64_t address,uint64_t size){
 CHECK(!lift_sync_depth&&!live&&address==4090&&size==120);
 unsigned n=atomic_fetch_add(&acquires,1)+1;
 if(failure)return failure==1?0:UINT64_MAX;
 if(n==1){atomic_store(&first_waiting,1);while(!atomic_load(&allow_first))sched_yield();}
 live=1;return n;
}
void lift_vc_memory_write_release(uint64_t token){
 CHECK(!lift_sync_depth&&live&&token<=8);observed[token-1]=guest[4090+4];
 CHECK(guest[4090+119]==0&&guest[4090-1]==0xa5&&guest[4090+120]==0xa5);
 live=0;atomic_fetch_add(&releases,1);
}
static uint64_t clock_us(void){return 0x123456789abcULL;}
static int sample(Me1PadSample*s){
 CHECK(lift_sync_depth==1&&!live);unsigned n=atomic_fetch_add(&samples,1)+1;
 me1_pad_neutral(s);s->buttons=0x1000u*n;s->lx=n;s->ly=n+10;s->rx=n+20;s->ry=n+30;
 s->l2=11;s->r2=22;s->orientation[0]=0.25f;s->acceleration[1]=1.5f;s->angular_velocity[2]=-2.5f;
 s->touch_num=2;s->touch[0].x=960;s->touch[0].y=475;s->touch[0].id=7;return 1;
}
static uint64_t call(const char*name,uint64_t handle,uint64_t address,uint64_t count){
 uint64_t a[38]={0},ret=0xdeadbeef;a[5]=handle;a[4]=address;a[3]=count;
 CHECK(me1_io_hle(name,a,guest,sizeof guest,&ret)==1);return ret;
}
static void*first(void*unused){(void)unused;CHECK(call("scePadReadState",1,4090,0)==0);return 0;}
static void*second(void*unused){(void)unused;CHECK(call("scePadRead",1,4090,64)==1);atomic_store(&second_done,1);return 0;}
static void aborted(int sig){(void)sig;for(unsigned i=0;i<120;i++)if(guest[4090+i]!=0xa5)_exit(91);if(atomic_load(&samples)!=1)_exit(92);write(1,"REJECTED_BEFORE_PUBLICATION\n",28);_exit(77);}
int main(int argc,char**argv){
 memset(guest,0xa5,sizeof guest);me1_io_reset();me1_io_set_strict(0);me1_io_set_pad_sampler(sample);me1_io_set_time_us(clock_us);
 if(argc>1){failure=!strcmp(argv[1],"zero")?1:2;signal(SIGABRT,aborted);call("scePadReadState",1,4090,0);return 90;}
 CHECK(call("scePadReadState",2,4090,0)==ME1_PAD_ERROR_INVALID_HANDLE);
 CHECK(call("scePadReadState",1,sizeof guest-119,0)==ME1_PAD_ERROR_INVALID_ARG);
 CHECK(call("scePadRead",1,4090,0)==ME1_PAD_ERROR_INVALID_ARG);
 CHECK(call("scePadRead",1,4090,65)==ME1_PAD_ERROR_INVALID_ARG);
 CHECK(call("scePadRead",1,4090,UINT64_MAX)==ME1_PAD_ERROR_INVALID_ARG);
 CHECK(!atomic_load(&samples)&&!atomic_load(&acquires));
 pthread_t a,b;CHECK(!pthread_create(&a,0,first,0));while(!atomic_load(&first_waiting))sched_yield();
 /* This takes IO4 while the first publisher waits on readback ownership. */
 me1_io_set_time_us(clock_us);CHECK(!pthread_create(&b,0,second,0));while(atomic_load(&samples)!=2)sched_yield();
 for(int i=0;i<10000;i++)sched_yield();CHECK(atomic_load(&acquires)==1&&!atomic_load(&second_done));
 /* Reset must not recycle an outstanding publication ticket. */
 me1_io_reset();atomic_store(&allow_first,1);CHECK(!pthread_join(a,0));CHECK(!pthread_join(b,0));
 CHECK(atomic_load(&samples)==2&&atomic_load(&acquires)==2&&atomic_load(&releases)==2);
 CHECK(observed[0]==1&&observed[1]==2&&guest[4090+4]==2);
 CHECK(call("scePadRead",1,4090,1)==1);CHECK(call("scePadRead",1,4090,64)==1);
 CHECK(atomic_load(&samples)==4&&atomic_load(&acquires)==4&&atomic_load(&releases)==4&&observed[2]==3&&observed[3]==4);
 puts("PAD_PUBLICATION_PASS FIFO mixed_reads returns samples_once invalid_no_consume reset crossing120 unlocked_provider no_lock_under_lease");
}
