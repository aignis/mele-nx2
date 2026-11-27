
#include "lift_2c0.h"
#include <switch.h>
#include <assert.h>
#include <stdatomic.h>
#include <pthread.h>
#include <setjmp.h>
#include <stdio.h>
static _Thread_local uint64_t allowed=7,mask=7;
static _Thread_local int role,fail_set,fail_info,fail_before,fail_priority,fail_after,mask_calls;
static _Thread_local int applied_priority=-1;
static _Atomic int done;
static jmp_buf fatal_jump;
static int persisted,aborted;
Result svcGetInfo(u64* out,int type,Handle h,u64 arg){assert(h==CUR_PROCESS_HANDLE);*out=allowed;return fail_info;}
Result svcGetThreadCoreMask(s32* ideal,u64* out,Handle h){assert(h==CUR_THREAD_HANDLE);*out=mask;*ideal=__builtin_ctzll(mask);return (++mask_calls&1)?fail_before:fail_after;}
Result svcGetThreadPriority(s32* out,Handle h){assert(h==CUR_THREAD_HANDLE);*out=applied_priority>=0?applied_priority:0x2c+role;return fail_priority;}
Result svcSetThreadPriority(Handle h,s32 p){assert(h==CUR_THREAD_HANDLE);applied_priority=p;return 0;}
Result svcSetThreadCoreMask(Handle h,s32 core,u64 value){assert(h==CUR_THREAD_HANDLE);assert(value==(1ull<<core));if(fail_set)return 9;mask=value;return 0;}
s32 svcGetCurrentProcessorNumber(void){return __builtin_ctzll(mask);}
void __wrap_abort(void){aborted++;longjmp(fatal_jump,1);}
static void fatal_sink(const Lift2c0Snapshot* given,void* ctx){
 assert(ctx==&persisted);Lift2c0Snapshot read;lift_2c0_snapshot(&read);
 assert(given->generation==read.generation);assert(read.roles[0].set_rc==9);
 assert(read.roles[0].before==7&&read.roles[0].after==7&&read.roles[0].chosen==1);
 persisted++;lift_2c0_set_fatal_sink(NULL,NULL); /* reentrant: mutex must be released */
}
static void* worker(void* arg){role=(int)(uintptr_t)arg;for(int i=0;i<2000;i++)lift_2c0_bind_role((Lift2c0Role)role);atomic_fetch_add(&done,1);return NULL;}
int main(){
 pthread_t t[4];for(uintptr_t i=0;i<4;i++)assert(!pthread_create(&t[i],NULL,worker,(void*)i));
 while(done<4){Lift2c0Snapshot s;lift_2c0_snapshot(&s);for(unsigned i=0;i<4;i++)if(s.roles[i].valid){Lift2c0Record r=s.roles[i];assert(r.process==7&&r.chosen==(i?2:1)&&r.after==r.chosen);assert(r.priority==(i==LIFT_2C0_CP?0x2b:0x2c+(int)i));assert(!r.info_rc&&!r.before_rc&&!r.priority_rc&&!r.set_rc&&!r.after_rc);}}
 for(int i=0;i<4;i++)assert(!pthread_join(t[i],NULL));Lift2c0Snapshot s;lift_2c0_snapshot(&s);assert(s.generation==8000);for(int i=0;i<4;i++)assert(s.roles[i].updates==2000);
 allowed=mask=1;for(role=0;role<4;role++)lift_2c0_bind_role((Lift2c0Role)role);lift_2c0_snapshot(&s);for(int i=0;i<4;i++)assert(s.roles[i].chosen==1&&s.roles[i].after==1);
 role=1;allowed=mask=7;fail_info=5;fail_before=6;fail_priority=7;fail_after=8;
 lift_2c0_bind_role(LIFT_2C0_CP);lift_2c0_snapshot(&s);
 assert(s.roles[1].info_rc==5&&s.roles[1].before_rc==6&&s.roles[1].priority_rc==7&&s.roles[1].set_rc==5&&s.roles[1].after_rc==8);
 fail_info=fail_before=fail_priority=fail_after=0;
 role=0;allowed=mask=7;fail_set=1;lift_2c0_set_fatal_sink(fatal_sink,&persisted);
 if(!setjmp(fatal_jump)){lift_2c0_bind("guest-cooperative",1);assert(0);}
 assert(persisted==1&&aborted==1);
 /* The previous callback unregistered itself: persistence is genuinely optional. */
 if(!setjmp(fatal_jump)){lift_2c0_bind("guest-cooperative",1);assert(0);}
 assert(persisted==1&&aborted==2);lift_2c0_snapshot(&s);assert(s.roles[0].set_rc==9);
 fail_set=0;lift_2c0_bind("shadPS4:GpuCommandProcessor",0);lift_2c0_bind("shadPS4:GpuSchedPriorityPendingOpsRunner",0);lift_2c0_bind("audio",0);
 lift_2c0_snapshot(&s);assert(s.roles[1].set_rc==0&&s.roles[2].after==2&&s.roles[3].after==2);
 puts("AFFINITY PASS roles/concurrency/single-core/fatal persistence outside mutex; no binder I/O");
}
