/* Real dispatch + cooperative scheduler/ctx_switch; synthetic HLE services.
 * No guest corpus, pause/context sampling, Vulkan, SD or console execution. */
#include <assert.h>
#include <stdlib.h>
#include <string.h>
#include <stdio.h>
#include "lift_hle_observer.h"
static void publishing(int slot);
static void reading(int slot);
#define LIFT_HLE_PUBLISH_HOOK(slot) publishing(slot)
#define LIFT_HLE_READ_HOOK(slot) reading(slot)
#ifndef LIFT_HLE_DISPATCH_SOURCE
#define LIFT_HLE_DISPATCH_SOURCE "../source/lift_dispatch.c"
#endif
#include LIFT_HLE_DISPATCH_SOURCE
extern void me1_threads_init(uint64_t);
extern int me1_thread_create(uint64_t,uint64_t);
extern void me1_yield(void);
static unsigned stages, checks, busy_reads, native_reads, midread;
static int worker_slot;
uint8_t *guest;
uint64_t shim_args[38], shim_ret;
const import_slot import_slots[] = {{0}};
const unsigned import_slots_len = 0;
const shim_entry shim_table[] = {{0}};
const unsigned shim_table_len = 0;
static const char *api;
const Me1Import *me1_import_by_entry(uint64_t site) { (void)site; return NULL; }
const char *me1_name_for(uint64_t site) { (void)site; return api; }
static void check(int slot, unsigned depth, uint64_t site, unsigned route) {
#ifdef LIFT_HLE_OBSERVER
    LiftHleSnapshot h;
    assert(lift_hle_observer_read(slot,&h)==LIFT_HLE_VALID);
    assert(h.value.depth==depth && h.value.site==site && h.value.route==route);
    if(depth) assert(h.value.identity==0xabc);
#else
    (void)slot;(void)depth;(void)site;(void)route;
#endif
    checks++;
}
static void publishing(int slot) {
#ifdef LIFT_HLE_OBSERVER
    LiftHleSnapshot h; memset(&h,0xff,sizeof h);
    assert(lift_hle_observer_read(slot,&h)==LIFT_HLE_BUSY);
    LiftHleSnapshot empty={0}; assert(!memcmp(&h,&empty,sizeof h));
    busy_reads++;
#else
    (void)slot;
#endif
}
static void reading(int slot) {
#ifdef LIFT_HLE_OBSERVER
    if(midread) { midread=0; lift_hle_observer_resolve(slot,LIFT_HLE_GENERIC); }
#else
    (void)slot;
#endif
}
void lift_trace(const char *kind,const char *name,uint64_t site,uint64_t a) {
    (void)name;(void)a;
    if(strcmp(kind,"HLE")) return;
    if(site>=0x500 && site<=0x520) {
        unsigned route=site==0x500?LIFT_HLE_MEMCPY:site==0x510?LIFT_HLE_MEMMOVE:LIFT_HLE_MEMSET;
        check(-1,1,site,route);
    }
}
void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r) {(void)n;(void)s;(void)a;(void)r;}
int lift_videoout_dispatch(const char *n,const uint64_t *a,uint64_t *r) {(void)n;(void)a;(void)r;return 0;}
int lift_equeue_dispatch(const char *n,const uint64_t *a,uint64_t *r) {(void)n;(void)a;(void)r;return 0;}
static void call(const char *name,uint64_t site) {
    api=name;host_shim_hit((const void *)0xabc,site);
}
uint64_t hle_dispatch(const char *name,const uint64_t *a) {
    (void)a;
    if(!strcmp(name,"outer")) {
        check(-1,1,0x100,LIFT_HLE_GENERIC);
        call("nested",0x200);
        check(-1,1,0x100,LIFT_HLE_GENERIC);
#ifdef LIFT_HLE_OBSERVER
        LiftHleSnapshot h; assert(lift_hle_observer_read(-1,&h)==LIFT_HLE_VALID);
        assert(h.value.event==LIFT_HLE_LEAVE && h.value.event_site==0x200 && h.value.event_depth==2);
#endif
        assert(stages==1);me1_yield();assert(stages==2);
        check(-1,1,0x100,LIFT_HLE_GENERIC);
    } else if(!strcmp(name,"nested")) {
        check(-1,2,0x200,LIFT_HLE_GENERIC);
        me1_yield();
        check(-1,2,0x200,LIFT_HLE_GENERIC);
    } else if(!strcmp(name,"fiber")) {
        worker_slot=me1_current_slot();assert(worker_slot==0);
        check(-1,2,0x200,LIFT_HLE_GENERIC); // suspended parent belongs to main
        check(0,1,0x300,LIFT_HLE_GENERIC);
        stages=1;me1_yield();
        check(0,1,0x300,LIFT_HLE_GENERIC);
        check(-1,1,0x100,LIFT_HLE_GENERIC);
        stages=2;
    } else assert(0 && "unexpected HLE");
    return 17;
}
static void worker(void) { call("fiber",0x300);check(0,0,0,0); }
static void exiting_worker(void) { call("pthread_exit",0x400);assert(0 && "exit returned"); }
void *recomp_lookup_guest(uint64_t fn) {return fn==1?(void *)worker:(void *)exiting_worker;}
static unsigned native_route;
void *__real_memmove(void *,const void *,size_t);
void *__wrap_memmove(void *d,const void *s,size_t n) {
    if(native_route) {check(-1,1,native_route==LIFT_HLE_MEMCPY?0x500:0x510,native_route);native_reads++;}
    return __real_memmove(d,s,n);
}
int main(void) {
    guest=calloc(1,128*1024*1024);assert(guest);
#ifdef LIFT_HLE_OBSERVER
    LiftHleSnapshot h,empty={0}; memset(&h,0xff,sizeof h);
    assert(lift_hle_observer_read(47,&h)==LIFT_HLE_UNKNOWN && !memcmp(&h,&empty,sizeof h));
    assert(lift_hle_observer_read(48,&h)==LIFT_HLE_UNKNOWN);
#endif
    me1_threads_init(LIFT_TLS_OFF);
    assert(me1_thread_create(1,0)==0);
    call("outer",0x100);check(-1,0,0,0);check(0,0,0,0);
    assert(stages==2);
    assert(me1_thread_create(2,0)==1);
    me1_yield();check(1,0,0,0);
#ifdef LIFT_HLE_OBSERVER
    assert(lift_hle_observer_read(1,&h)==LIFT_HLE_VALID);
    assert(h.value.event==LIFT_HLE_RETIRE && h.value.event_site==0x400 && h.value.event_depth==1);
    LiftHleFrame old;lift_hle_observer_enter(1,0xabc,0x401,&old);
    lift_hle_observer_reset(1);lift_hle_observer_leave(&old);check(1,0,0,0);
#endif
    memcpy(guest+128,"abcdef",7);
    shim_args[5]=256;shim_args[4]=128;shim_args[3]=7;
    native_route=LIFT_HLE_MEMCPY;call("memcpy",0x500);native_route=0;
    assert(shim_ret==256 && !memcmp(guest+256,"abcdef",7));check(-1,0,0,0);
    shim_args[5]=257;shim_args[4]=256;shim_args[3]=6;
    native_route=LIFT_HLE_MEMMOVE;call("memmove",0x510);native_route=0;
    assert(shim_ret==257 && !memcmp(guest+257,"abcdef",6));check(-1,0,0,0);
    shim_args[5]=256;shim_args[4]='x';shim_args[3]=3;
    call("memset",0x520);assert(!memcmp(guest+256,"xxx",3));check(-1,0,0,0);
    assert(native_reads==2);
#ifdef LIFT_HLE_OBSERVER
    LiftHleFrame f;lift_hle_observer_enter(-1,0xabc,0x600,&f);
    midread=1;memset(&h,0xff,sizeof h);
    assert(lift_hle_observer_read(-1,&h)==LIFT_HLE_BUSY && !memcmp(&h,&empty,sizeof h));
    lift_hle_observer_leave(&f);check(-1,0,0,0);
    assert(busy_reads>100);
    printf("HLE_OBSERVER_PASS checks=%u busy_reads=%u native_reads=%u real_fiber_yield=1 exit_retired=1\n",checks,busy_reads,native_reads);
#else
    puts("HLE_DISABLED_PASS");
#endif
    free(guest);return 0;
}
