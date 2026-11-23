#include <assert.h>
#include <pthread.h>
#include <stdio.h>
#include "lift_hle_observer_impl.h"
static unsigned done;
static void *writer(void *arg) {
    (void)arg;
    for(unsigned i=0;i<20000;i++) {
        LiftHleFrame a,b;
        lift_hle_observer_enter(-1,0xaaa,0x100,&a);
        lift_hle_observer_resolve(-1,LIFT_HLE_GENERIC);
        lift_hle_observer_enter(-1,0xbbb,0x200,&b);
        lift_hle_observer_leave(&b);lift_hle_observer_leave(&a);
    }
    __atomic_store_n(&done,1,__ATOMIC_RELEASE);return NULL;
}
int main(void) {
    pthread_t thread;unsigned valid=0,busy=0;
    lift_hle_observer_reset(-1);
    assert(!pthread_create(&thread,NULL,writer,NULL));
    do {
        LiftHleSnapshot s,empty={0};int status=lift_hle_observer_read(-1,&s);
        if(status==LIFT_HLE_BUSY) {assert(!__builtin_memcmp(&s,&empty,sizeof s));busy++;continue;}
        assert(status==LIFT_HLE_VALID && s.generation && !(s.generation&1));valid++;
        LiftHleValue v=s.value;
        assert(v.lifetime==1 && v.depth<=2);
        if(v.depth==0) assert(v.identity==0 && v.site==0);
        if(v.depth==1) assert(v.identity==0xaaa && v.site==0x100);
        if(v.depth==2) assert(v.identity==0xbbb && v.site==0x200);
    } while(!__atomic_load_n(&done,__ATOMIC_ACQUIRE));
    assert(!pthread_join(thread,NULL));assert(valid && busy);
    printf("HLE_STRESS_PASS valid=%u busy=%u publications=100001\n",valid,busy);return 0;
}
