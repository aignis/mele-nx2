/* SPDX-License-Identifier: MIT */
#include "lift_2c0.h"
#include <stdlib.h>
#include <string.h>
#if defined(__SWITCH__) || defined(LIFT_2C0_TEST)
#include <switch.h>
static Mutex records_mutex;
#define LOCK() mutexLock(&records_mutex)
#define TRY_LOCK() mutexTryLock(&records_mutex)
#define UNLOCK() mutexUnlock(&records_mutex)
#else
#include <pthread.h>
static pthread_mutex_t records_mutex=PTHREAD_MUTEX_INITIALIZER;
#define LOCK() pthread_mutex_lock(&records_mutex)
#define TRY_LOCK() (pthread_mutex_trylock(&records_mutex)==0)
#define UNLOCK() pthread_mutex_unlock(&records_mutex)
#endif
static Lift2c0Snapshot records;
static Lift2c0FatalSink fatal_sink;
static void *fatal_context;
void lift_2c0_set_fatal_sink(Lift2c0FatalSink sink,void *context){LOCK();fatal_sink=sink;fatal_context=context;UNLOCK();}
void lift_2c0_snapshot(Lift2c0Snapshot *out){if(!out)return;LOCK();*out=records;UNLOCK();}
int lift_2c0_try_snapshot(Lift2c0Snapshot *out){if(!out)return 0;if(!TRY_LOCK())return -2;*out=records;UNLOCK();return 1;}
void lift_2c0_bind_role(Lift2c0Role role){
 if((unsigned)role>=LIFT_2C0_ROLES)return;
#if defined(__SWITCH__) || defined(LIFT_2C0_TEST)
 Lift2c0Record r={0};r.ideal=-1;r.priority=-1;
 r.info_rc=svcGetInfo(&r.process,InfoType_CoreMask,CUR_PROCESS_HANDLE,0);
 r.before_rc=svcGetThreadCoreMask(&r.ideal,&r.before,CUR_THREAD_HANDLE);
 r.priority_rc=svcGetThreadPriority(&r.priority,CUR_THREAD_HANDLE);
 uint64_t g=r.process & (0-r.process),rest=r.process & ~g;
 r.chosen=role==LIFT_2C0_GUEST?g:(rest?(rest & (0-rest)):g);
 r.set_rc=(R_SUCCEEDED(r.info_rc)&&r.chosen)
  ?svcSetThreadCoreMask(CUR_THREAD_HANDLE,__builtin_ctzll(r.chosen),r.chosen)
  :(r.info_rc?r.info_rc:1);
 r.after_rc=svcGetThreadCoreMask(&r.ideal,&r.after,CUR_THREAD_HANDLE);
 r.core_now=svcGetCurrentProcessorNumber();r.valid=1;
 int fatal=role==LIFT_2C0_GUEST&&(R_FAILED(r.set_rc)||R_FAILED(r.after_rc)||r.after!=r.chosen);
 Lift2c0FatalSink sink=NULL;void *ctx=NULL;Lift2c0Snapshot final;
 LOCK();r.updates=records.roles[role].updates+1;records.roles[role]=r;++records.generation;
 if(fatal){final=records;sink=fatal_sink;ctx=fatal_context;}
 UNLOCK();
 if(fatal){if(sink)sink(&final,ctx);abort();}
#else
 (void)role; /* host bench has no Horizon SVCs; getters remain available */
#endif
}
void lift_2c0_bind(const char *name,int guest){
 if(guest){lift_2c0_bind_role(LIFT_2C0_GUEST);return;}
 if(!name)return;
 if(!strcmp(name,"shadPS4:GpuCommandProcessor"))lift_2c0_bind_role(LIFT_2C0_CP);
 else if(!strcmp(name,"shadPS4:GpuSchedPriorityPendingOpsRunner"))lift_2c0_bind_role(LIFT_2C0_PENDING_OPS);
 else if(!strcmp(name,"audio"))lift_2c0_bind_role(LIFT_2C0_AUDIO);
}
