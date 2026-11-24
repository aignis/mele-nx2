#define _POSIX_C_SOURCE 200809L
#define LIFT_CPU_BUDGET 1
#define LIFT_CPU_BUDGET_PERIOD 4u
#define LIFT_CPU_BUDGET_WINDOW 2u
#include <stdint.h>
static uint64_t tick,reads;
static uint64_t fake_now(void){reads++;return tick;}
#define LIFT_CPU_BUDGET_NOW() fake_now()
#include "lift_cpu_budget_impl.h"
#include <assert.h>
#include <pthread.h>
static LiftCpuBudgetSnapshot get(int slot){LiftCpuBudgetSnapshot v;assert(lift_cpu_budget_read(slot,&v));return v;}
static void *writer(void *unused){(void)unused;for(unsigned i=0;i<10000;i++){LiftCpuBudgetFrame f;tick+=3;lift_cpu_budget_enter(4,&f);tick+=2;lift_cpu_budget_leave(&f);}return NULL;}
int main(void){LiftCpuBudgetFrame a,b,c,unused;LiftCpuBudgetSnapshot v;
 assert(!lift_cpu_budget_read(99,&v));lift_cpu_budget_enter(99,&unused);lift_cpu_budget_leave(&unused);assert(!reads);
 tick=10;lift_cpu_budget_enter(-1,&a);tick=30;lift_cpu_budget_leave(&a);
 tick=50;lift_cpu_budget_enter(-1,&a);lift_cpu_budget_wait_hint(-1);
 tick=60;lift_cpu_budget_switch(-1,0);v=get(-1);assert(v.phase==3&&v.at_ns==60&&v.active);tick=70;lift_cpu_budget_enter(0,&b);tick=80;lift_cpu_budget_leave(&b);
 tick=90;lift_cpu_budget_switch(0,-1);tick=100;lift_cpu_budget_leave(&a);
 v=get(-1);assert(v.guest_ns==20&&v.hle_ns==40&&v.suspended_ns==30&&v.sample_wall_ns==90&&v.hle_inclusive_ns==70&&v.wait_hint_inclusive_ns==50&&v.windows==1&&!v.active);
 tick=110;lift_cpu_budget_switch(-1,0);lift_cpu_budget_enter(0,&b);tick=120;lift_cpu_budget_leave(&b);v=get(0);assert(v.guest_ns==10&&v.hle_ns==20&&v.suspended_ns==20&&v.sample_wall_ns==50);
 uint64_t old=reads;for(unsigned i=0;i<2;i++){tick+=10;lift_cpu_budget_enter(-1,&a);tick+=10;lift_cpu_budget_leave(&a);}assert(reads==old);
 tick=200;lift_cpu_budget_enter(3,&a);tick=210;lift_cpu_budget_enter(3,&c);tick=220;lift_cpu_budget_leave(&c);tick=230;lift_cpu_budget_reset(3);lift_cpu_budget_leave(&a);
 v=get(3);assert(v.partial_windows==1&&v.sample_wall_ns==30&&v.hle_ns==30&&v.hle_inclusive_ns==30&&!v.active);
 tick=240;lift_cpu_budget_enter(3,&a);assert(get(3).active);tick=250;lift_cpu_budget_leave(&a);tick=260;lift_cpu_budget_enter(3,&a);tick=270;lift_cpu_budget_leave(&a);
 v=get(3);assert(v.lifetime==1&&v.windows==1&&v.guest_ns+v.hle_ns+v.suspended_ns==v.sample_wall_ns);
 /* Reader never races owner scalars: only scalar atomic publication. */
 pthread_t thread;assert(!pthread_create(&thread,NULL,writer,NULL));for(unsigned i=0;i<50000;i++){if(lift_cpu_budget_read(4,&v))assert(v.sampled_calls<=v.outer_calls&&v.outer_calls<=v.calls);}assert(!pthread_join(thread,NULL));
 v=get(4);char line[1024];assert(lift_cpu_budget_format(4,&v,line,sizeof line)>0);assert(strstr(line,"schema=1")&&strstr(line,"suspended_ns="));
 char tiny[8];assert(lift_cpu_budget_format(4,&v,tiny,sizeof tiny)>=(int)sizeof tiny);

#define SET_MAX(n) v.n=UINT64_MAX;
 LIFT_CPU_BUDGET_FIELDS(SET_MAX)
#undef SET_MAX
 assert(lift_cpu_budget_format(4,&v,line,sizeof line)<(int)sizeof line && strstr(line,"phase=18446744073709551615"));
 puts("CPU_BUDGET_ACCOUNTING_SUSPENSION_NESTING_LIFETIME_PUBLICATION_PASS");return 0;}
