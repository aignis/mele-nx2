#include <assert.h>
#include <stdatomic.h>
#include <sched.h>
#include "lift_2c0.c"
static atomic_int gate;
static void *owner(void *p){(void)p;pthread_mutex_lock(&records_mutex);atomic_store(&gate,1);while(atomic_load(&gate)==1)sched_yield();pthread_mutex_unlock(&records_mutex);return 0;}
int main(void){pthread_t t;assert(!pthread_create(&t,0,owner,0));while(!atomic_load(&gate))sched_yield();Lift2c0Snapshot s;assert(lift_2c0_try_snapshot(&s)==-2);atomic_store(&gate,2);pthread_join(t,0);assert(lift_2c0_try_snapshot(&s)==1);}
