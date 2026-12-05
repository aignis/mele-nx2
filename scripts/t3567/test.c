#define LIFT_MUTEX_DIAG_TEST 1
#include "../../runtime/switch/source/lift_mutex_failure.c"
#include <assert.h>
#include <string.h>
#include <stdio.h>
static Result injected;static unsigned calls,events,breaks,queries;static u32 lock=0x40001234;
Result __real_svcArbitrateLock(Handle o,u32*m,Handle r){assert(o==0x1234 && m==&lock && r==0x5678);calls++;return injected;}
Result svcQueryMemory(MemoryInfo*m,u32*p,uintptr_t a){queries++;m->addr=a;m->size=16;m->perm=Perm_R;*p=0;return 0;}
Result svcGetThreadId(u64*t,Handle h){assert(h==CUR_THREAD_HANDLE);*t=7682;return 0;}
Result svcOutputDebugString(const char*s,uint64_t n){assert(n<=strlen(s));return 0;}
void lift_terminal_values(const char*e,uint64_t a,uint64_t b,uint64_t c,uint64_t d){
 (void)b;(void)c;(void)d;events++;
 if(!strcmp(e,"mutex_failure")){assert(a==injected);/* sink recursively hits same error: observer must not recurse */assert(__wrap_svcArbitrateLock(0x1234,&lock,0x5678)==injected);}
}
__attribute__((noinline)) static void original_mutex_error_path(void){Result rc=__wrap_svcArbitrateLock(0x1234,&lock,0x5678);if(rc)breaks++;}
int main(void){
 injected=0;original_mutex_error_path();assert(calls==1 && !events && !queries && !breaks);
 for(unsigned i=0;i<2;i++){
 injected=i?0xe401:0xd401;errno=73;original_mutex_error_path();assert(errno==73);
 assert(lock==0x40001234 && lift_mutex_failure.result==0xd401);
 assert(lift_mutex_failure.owner==0x1234 && lift_mutex_failure.requester==0x5678);
 assert(lift_mutex_failure.state_valid && lift_mutex_failure.state==lock);
 assert(lift_mutex_failure.tid==7682 && lift_mutex_failure.frames>0 && lift_mutex_failure.frames<=12);
 }
 assert(breaks==2 && calls==4 && lift_mutex_failure.sequence==1);
 puts("PASS success silent; two injected errors preserved; original abort decisions unchanged; owner/requester/state/tid/bounded frames; sink reentry bounded");return 0;
}
