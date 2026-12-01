#include <assert.h>
#include <string.h>
#include "switch_under_test.c"
_Thread_local LiftGuestContext *lift_host_active_context_v2;
static int logs,bindlogs;static char first[128];
void lift_session_boot_trace(const char*s,int64_t a,int b,const char*d){(void)a;(void)b;if(!strcmp(s,"profiler.first_fatal")){logs++;strncpy(first,d,127);}if(!strcmp(s,"profiler.bind.trace"))bindlogs++;}
int lift_pf_write(const void*a,size_t b,void*c){(void)a;(void)b;(void)c;return 1;}void lift_pf_close(int a){(void)a;}
void svcSleepThread(int64_t x){(void)x;}
int pc_drain(PfCapture*a,PcSink b,void*c){(void)a;(void)b;(void)c;return 1;}
int pc_seal(PfCapture*a,PcSink b,void*c){(void)a;(void)b;(void)c;return 1;}
size_t pf_bind_trace(PfBindTrace*a,size_t n){assert(n==512);a[0]=(PfBindTrace){1,2,3,4,5,6,1};return 1;}
int main(void){
 assert(pf_switch_mark(1,1)==-1);atomic_store(&ready,1);assert(pf_switch_mark(1,0)==-1);assert(!pf_switch_mark(7,44));assert(pf_switch_mark(8,55)==-1);assert(mark_id==7&&mark_ns==44&&atomic_load(&mark_state)==2&&atomic_load(&rejected)==3);
 const char *names[]={"OFF","ARMED","RUN","DONE","PART","FAIL"};for(unsigned i=0;i<6;i++){atomic_store(&visible,i);assert(!strcmp(pf_switch_status(),names[i]));}atomic_store(&visible,99);assert(!strcmp(pf_switch_status(),"OFF"));
 atomic_store(&reason,PC_START);pf_switch_failure();assert(atomic_load(&reason)==PC_START&&logs==0);atomic_store(&reason,0);pf_switch_failure();pf_switch_failure();assert(atomic_load(&reason)==PC_FATAL);
#ifdef EXPECT_TRACE
 assert(logs==1&&first_fatal_ns==123&&atomic_load(&fatal_published)==1);assert(strstr(first,"ns=123"));atomic_store(&sample_done,1);writer(0);assert(bindlogs==1);
#else
 assert(logs==0);
#endif
 return 0;}
