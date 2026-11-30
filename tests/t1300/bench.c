#include "profiler.h"
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#define LIFT_HLE_OBSERVER 1
#include "lift_hle_observer_impl.h"
static unsigned long long now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (unsigned long long)t.tv_sec*1000000000+t.tv_nsec;}
int main(int n,char**v){int on=n>1?atoi(v[1]):0;int key;pf_configure(on);pf_activate(&key,1);pf_event(PF_ROOT,0,0);pf_event(PF_ENTER,1,4096);unsigned long long a=now();
 for(unsigned i=0;i<200000;i++){LiftHleFrame f;lift_hle_observer_enter(-1,1,0x100000001ULL,&f);pf_event(PF_HLE_IN,0,0);pf_wait_publish(4,1);pf_wait_publish(4,0);pf_event(PF_HLE_OUT,0,0);lift_hle_observer_leave(&f);}
 printf("%d %llu\n",on,now()-a);}
