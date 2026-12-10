/* SPDX-License-Identifier: MIT */
#include "lift_2c0.h"
#include "lift_affinity_policy.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#if defined(__SWITCH__) || defined(LIFT_2C0_TEST)
#include <switch.h>
static Mutex records_mutex;
#define LOCK() mutexLock(&records_mutex)
#define UNLOCK() mutexUnlock(&records_mutex)
#else
#include <pthread.h>
static pthread_mutex_t records_mutex=PTHREAD_MUTEX_INITIALIZER;
#define LOCK() pthread_mutex_lock(&records_mutex)
#define UNLOCK() pthread_mutex_unlock(&records_mutex)
#endif
/* T61 changes service placement only. Guest owner policy/corpus stay ad4b4a71.
 * The ordinal is among effective process rights, never a physical core count.
 * This option is for blocked preparation; enabling it does not authorize native graphics. */
#ifdef LIFT_T61_SERVICE_CORE_ORDINAL
#if LIFT_T61_SERVICE_CORE_ORDINAL < 1 || LIFT_T61_SERVICE_CORE_ORDINAL > 63
#error "T61 service ordinal must leave the first permitted core for guest"
#endif
static uint64_t t61_service_mask(uint64_t permitted) {
 for(unsigned i=0;i<LIFT_T61_SERVICE_CORE_ORDINAL && permitted;i++) permitted&=permitted-1;
 return permitted & (0-permitted);
}
#endif
static Lift2c0Snapshot records;
static uint32_t role_handles[LIFT_2C0_ROLES];
uint32_t lift_2c0_role_handle(Lift2c0Role role){return (unsigned)role<LIFT_2C0_ROLES?__atomic_load_n(&role_handles[role],__ATOMIC_ACQUIRE):0u;}
void lift_2c0_forget_handle(uint32_t h){for(unsigned r=1;r<LIFT_2C0_ROLES;r++){uint32_t expected=h;__atomic_compare_exchange_n(&role_handles[r],&expected,0,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);}}
static Lift2c0FatalSink fatal_sink;
static void *fatal_context;
void lift_2c0_set_fatal_sink(Lift2c0FatalSink sink,void *context){LOCK();fatal_sink=sink;fatal_context=context;UNLOCK();}
void lift_2c0_snapshot(Lift2c0Snapshot *out){if(!out)return;LOCK();*out=records;UNLOCK();}
#if defined(LIFT_T61_SERVICE_CORE_ORDINAL) || defined(LIFT_T73_SIX_CORE)
int lift_2c0_profile_available(void) {
 int ready=1;
 LOCK();
 for(unsigned i=
#ifdef LIFT_T73_SIX_CORE
 LIFT_2C0_GUEST
#else
 LIFT_2C0_CP
#endif
 ;i<LIFT_2C0_ROLES;i++) {
  const Lift2c0Record *r=&records.roles[i];
  if(r->valid && r->set_rc==LIFT_2C0_PROFILE_UNAVAILABLE) {ready=0;break;}
  if(!r->valid || r->info_rc || r->before_rc || r->priority_rc || r->set_rc ||
     r->after_rc || !lift_affinity_binding_valid(r->process,r->chosen,r->after,r->ideal,r->core_now))ready=-1;
 }
 UNLOCK();return ready;
}
#endif
static void lift_2c0_bind_role_prio(Lift2c0Role role,int32_t priority_override,const char *label){
 if((unsigned)role>=LIFT_2C0_ROLES)return;
#ifdef __SWITCH__
 { Thread *self=threadGetSelf(); if(self && self->handle) __atomic_store_n(&role_handles[role],(uint32_t)self->handle,__ATOMIC_RELEASE); }
#endif
#if defined(__SWITCH__) || defined(LIFT_2C0_TEST)
 Lift2c0Record r={0};r.ideal=-1;r.priority=-1;
 r.info_rc=svcGetInfo(&r.process,InfoType_CoreMask,CUR_PROCESS_HANDLE,0);
 r.before_rc=svcGetThreadCoreMask(&r.ideal,&r.before,CUR_THREAD_HANDLE);
 if(priority_override>=0) r.priority_rc=svcSetThreadPriority(CUR_THREAD_HANDLE,(uint32_t)priority_override);
 if(!r.priority_rc) r.priority_rc=svcGetThreadPriority(&r.priority,CUR_THREAD_HANDLE);
 uint64_t g=r.process & (0-r.process),rest=r.process & ~g;
#ifdef LIFT_T73_SIX_CORE
 (void)rest;
 unsigned ordinal=role==LIFT_2C0_GUEST?0:(role==LIFT_2C0_CP || role==LIFT_2C0_PENDING_OPS?4:5);
 r.chosen=lift_affinity_six_available(r.process)?lift_affinity_nth(r.process,ordinal):0;
#elif defined(LIFT_T61_SERVICE_CORE_ORDINAL)
 (void)rest;
 r.chosen=role==LIFT_2C0_GUEST?g:t61_service_mask(r.process);
#else
 r.chosen=role==LIFT_2C0_GUEST?g:(rest?(rest & (0-rest)):g);
#endif
 r.set_rc=(R_SUCCEEDED(r.info_rc)&&r.chosen)
  ?svcSetThreadCoreMask(CUR_THREAD_HANDLE,__builtin_ctzll(r.chosen),lift_affinity_requested(r.process,r.chosen))
  :(r.info_rc?r.info_rc:1);
#ifdef LIFT_T73_SIX_CORE
 if(R_SUCCEEDED(r.info_rc) && !r.chosen)r.set_rc=LIFT_2C0_PROFILE_UNAVAILABLE;
#elif defined(LIFT_T61_SERVICE_CORE_ORDINAL)
 if(role!=LIFT_2C0_GUEST && R_SUCCEEDED(r.info_rc) && !r.chosen)
  r.set_rc=LIFT_2C0_PROFILE_UNAVAILABLE;
#endif
 r.after_rc=svcGetThreadCoreMask(&r.ideal,&r.after,CUR_THREAD_HANDLE);
 r.core_now=svcGetCurrentProcessorNumber();r.valid=1;
 if(label){
  fprintf(stderr,"LIFT_2C0_BIND name=%s role=%u core=%d ideal=%d prio=%d chosen=%llx after=%llx rc=%x,%x,%x\n",
          label,(unsigned)role,r.core_now,r.ideal,r.priority,(unsigned long long)r.chosen,
          (unsigned long long)r.after,r.priority_rc,r.set_rc,r.after_rc);
 }
#if defined(LIFT_T61_SERVICE_CORE_ORDINAL) || defined(LIFT_T73_SIX_CORE)
 /* A failed or downgraded service binding invalidates a comparison, too. */
 int fatal=R_FAILED(r.info_rc)||R_FAILED(r.before_rc)||R_FAILED(r.priority_rc)||
           R_FAILED(r.set_rc)||R_FAILED(r.after_rc)||
           !lift_affinity_binding_valid(r.process,r.chosen,r.after,r.ideal,r.core_now);
#else
 int fatal=role==LIFT_2C0_GUEST&&(R_FAILED(r.set_rc)||R_FAILED(r.after_rc)||r.after!=r.chosen);
#endif
 Lift2c0FatalSink sink=NULL;void *ctx=NULL;Lift2c0Snapshot final;
 LOCK();r.updates=records.roles[role].updates+1;records.roles[role]=r;++records.generation;
 if(fatal){final=records;sink=fatal_sink;ctx=fatal_context;}
 UNLOCK();
 if(fatal){if(sink)sink(&final,ctx);abort();}
#else
 (void)role; (void)priority_override; (void)label; /* host bench has no Horizon SVCs; getters remain available */
#endif
}
void lift_2c0_bind_role(Lift2c0Role role){
 lift_2c0_bind_role_prio(role,role==LIFT_2C0_CP?0x2b:-1,NULL);
}
void lift_2c0_bind(const char *name,int guest){
 if(guest){lift_2c0_bind_role(LIFT_2C0_GUEST);return;}
 if(!name)return;
 if(!strcmp(name,"shadPS4:GpuCommandProcessor"))lift_2c0_bind_role(LIFT_2C0_CP);
 else if(!strcmp(name,"shadPS4:GpuSchedPriorityPendingOpsRunner"))lift_2c0_bind_role(LIFT_2C0_PENDING_OPS);
 else if(!strcmp(name,"audio"))lift_2c0_bind_role(LIFT_2C0_AUDIO);
#ifdef LIFT_T73_SIX_CORE
 else if(!strcmp(name,"me1:DrawRec"))lift_2c0_bind_role_prio(LIFT_2C0_AUX,0x2b,name);
 else if(!strcmp(name,"input"))lift_2c0_bind_role(LIFT_2C0_INPUT);
 else lift_2c0_bind_role(LIFT_2C0_AUX);
#else
 else if(!strcmp(name,"me1:DrawRec"))lift_2c0_bind_role_prio(LIFT_2C0_PENDING_OPS,0x2b,name);
#endif
}
