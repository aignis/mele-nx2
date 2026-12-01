#include "partial-mode.h"
#if defined(LIFT_SAFE_PARTIAL_MODE) && LIFT_SAFE_PARTIAL_MODE
#include <string.h>
#include <time.h>
static LiftSafeState *session;
static LiftPartialSink sink;static void *sink_cookie;
static _Atomic unsigned stopped,record_state,service_claim;
static _Atomic int persist_status;
static LiftSafeFrame first;
static _Thread_local unsigned depth;
_Noreturn void lift_partial_park(void){for(;;){struct timespec t={0,1000000};nanosleep(&t,0);}}
static void abort_partial(void *p){(void)p;lift_partial_park();}
int lift_partial_init(LiftSafeState *s,const LiftSafeRow *rows,size_t count,LiftPartialSink writer,void *cookie){
 if(session || atomic_load(&stopped) || !writer || !lift_safe_init(s,rows,count,0))return 0;
 if(!lift_safe_arm(s))return 0;session=s;sink=writer;sink_cookie=cookie;return 1;
}
int lift_partial_stopped(void){return atomic_load_explicit(&stopped,memory_order_acquire)!=0;}
void lift_partial_capture(const LiftSafeFrame *f){
 atomic_store_explicit(&stopped,1,memory_order_release);if(session)lift_safe_request_stop(session);
 unsigned expected=0;if(atomic_compare_exchange_strong_explicit(&record_state,&expected,1,memory_order_acq_rel,memory_order_acquire)){first=*f;atomic_store_explicit(&record_state,2,memory_order_release);}
}
int lift_partial_snapshot(LiftSafeFrame *out){if(!out||atomic_load_explicit(&record_state,memory_order_acquire)!=2)return 0;*out=first;return 1;}
int lift_partial_enter(void){
 if(!session||lift_partial_stopped())return 0;
 if(!depth){if(!lift_safe_bind(session,0,abort_partial,0))return 0;}
 else if(!lift_safe_enter(session))return 0;
 ++depth;return 1;
}
void lift_partial_leave(void){if(lift_partial_stopped())lift_partial_park();if(!depth)return;if(--depth)lift_safe_leave(session);else lift_safe_unbind();}
int lift_partial_service(void){
 if(atomic_load_explicit(&record_state,memory_order_acquire)!=2)return 0;
 unsigned expected=0;if(atomic_compare_exchange_strong_explicit(&service_claim,&expected,1,memory_order_acq_rel,memory_order_acquire)){
  int rc=sink&&sink(sink_cookie,&first);atomic_store_explicit(&persist_status,rc?1:-1,memory_order_release);
 }
 return atomic_load_explicit(&persist_status,memory_order_acquire);
}
#ifndef LIFT_SAFE_TEST_ONLY
int lift_partial_start_linked(void){
 extern int lift_bounded_metadata_v2_validate(void);if(!lift_bounded_metadata_v2_validate())return 0;
 static LiftSafeState state;extern const LiftSafeRow __lift_safe_rows_v2_begin[],__lift_safe_rows_v2_end[];
 uintptr_t begin=(uintptr_t)__lift_safe_rows_v2_begin,end=(uintptr_t)__lift_safe_rows_v2_end;
 if(end<begin || (end-begin)%sizeof(LiftSafeRow))return 0;
 return lift_partial_init(&state,__lift_safe_rows_v2_begin,(end-begin)/sizeof(LiftSafeRow),lift_partial_terminal_sink,0);
}
#endif
#endif
