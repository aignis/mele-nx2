#define _GNU_SOURCE
#include "partial-mode.h"
#include "guest_context.h"
#include "lift_terminal_runtime.h"
#include <assert.h>
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
#include <errno.h>
struct State{uint64_t r[16];uint8_t v[32][16];uint64_t flags,fpcr,fpsr;}input,output;
uint64_t before_sp,after_sp,canary,request_target=0x1011,request_operation=2,native_target; 
#ifdef __aarch64__
extern void safe_test_run(void),test_owner(void),test_local(void);
#else
static void test_owner(void){}static void test_local(void){}
#endif
static LiftSafeState state;static int fail_io,short_io;static _Atomic int unexpected_return,real_exit_called;
ssize_t lift_terminal_test_write(int fd,const void *p,size_t n){if(fail_io){errno=EIO;return -1;}if(short_io)return write(fd,p,n/2);return write(fd,p,n);}
int lift_terminal_test_fsync(int fd){return fsync(fd);}
int me1_current_slot(void){return -1;}
void __real_exit(int code){(void)code;atomic_store(&real_exit_called,1);pthread_exit(0);}
void __real__exit(int code){__real_exit(code);}
extern void __wrap_exit(int);
void lift_wg_start(void);
static void *blocked_exit(void *p){(void)p;__wrap_exit(0);atomic_store(&unexpected_return,1);return 0;}
#include "actual-callback.h"
uint64_t call_guest_cb(void *fn,uint64_t base,uint64_t fs,uint64_t sp,uint64_t a,uint64_t b,uint64_t c){
 (void)fn;(void)base;(void)fs;(void)sp;(void)a;(void)b;(void)c;
#ifdef __aarch64__
 safe_test_run();
#else
 LiftSafeFrame f={.target=request_target,.owner=0x1000,.site=0x1008,.operation=LIFT_SAFE_JUMP_LIVE};memcpy(f.gpr,input.r,sizeof f.gpr);memcpy(f.vectors,input.v,sizeof f.vectors);
 assert(!lift_safe_resolve_frame(&f).host);lift_safe_unresolved(&f);
#endif
 atomic_store(&unexpected_return,1);return 0;
}
static void *guest_route(void *p){
 assert(lift_partial_enter());
 uint64_t rejected=request_target;request_target=0x1010;
#ifdef __aarch64__
 for(unsigned fl=0;fl<16;fl++)for(unsigned soft=0;soft<8;soft++){
  input.flags=(uint64_t)fl<<28;input.fpcr=0x400000;input.fpsr=0x1f;
  LiftGuestContext *ctx=lift_guest_context_current();ctx->pf=soft&1;ctx->af=(soft>>1)&1;ctx->df=(soft>>2)&1;
  for(unsigned target=0;target<3;target++){
   request_target=target==0?0x1010:target==1?0x2000:native_target;
   request_operation=2;
   safe_test_run();assert(!memcmp(&input,&output,sizeof input));assert(before_sp==after_sp && canary==0x1234);
   if(target){request_operation=1;safe_test_run();assert(!memcmp(&input,&output,sizeof input));assert(before_sp==after_sp && canary==0x1234);request_operation=2;}
   assert(ctx->pf==(soft&1)&&ctx->af==((soft>>1)&1)&&ctx->df==((soft>>2)&1));
  }
 }
 LiftSafeFrame call={.target=0x2000,.owner=0x1000,.site=0x1008,.operation=LIFT_SAFE_CALL};
 extern LiftSafeResult lift_bounded_resolve_frame(LiftSafeFrame *);
 assert(lift_bounded_resolve_frame(&call).mode==LIFT_SAFE_ENTRY);
#else
 LiftSafeFrame local={.target=0x1010,.owner=0x1000,.site=0x1008,.operation=LIFT_SAFE_JUMP_LIVE};assert(lift_safe_resolve_frame(&local).mode==LIFT_SAFE_LOCAL);
#endif
 request_target=rejected;
 if(!strcmp((const char *)p,"internal-call"))request_operation=1;
 (void)lsp_call_guest_cb(0,0,0,UINT64_MAX,0,0,0); /* actual qsort/execute_once callback admission */
 atomic_store(&unexpected_return,1);return 0;
}
static int close_called;
static int forbidden_close(void *p){(void)p;close_called++;return 1;}
int main(int argc,char **argv){
 assert(argc==3);char *mode=argv[1];if(!strcmp(mode,"entry-reject"))request_target=0x1000;
 if(!strcmp(mode,"wrong-owner"))request_target=0x1020;
 if(!strcmp(mode,"ambiguous"))request_target=0x1030;assert(lift_terminal_init(argv[2],"test130","partial"));
 static LiftSafeRow rows[]={{0x1000,0x1000,0,1,LIFT_SAFE_ABI_ENTRY},{0x1010,0x1000,0,2,LIFT_SAFE_ABI_LOCAL},{0x1020,0x9999,0,2,LIFT_SAFE_ABI_LOCAL},{0x1030,0x1000,0,2,LIFT_SAFE_ABI_LOCAL},{0x1030,0x1000,0,2,LIFT_SAFE_ABI_LOCAL}};
 extern void native_stub(void);native_target=(uintptr_t)native_stub;
 for(unsigned i=0;i<5;i++)rows[i].host_rel=(int64_t)((uintptr_t)(i?test_local:test_owner)-(uintptr_t)&rows[i].host_rel);
 LiftSafeState bad;rows[1].abi=2;assert(!lift_safe_init(&bad,rows,5,0));rows[1].abi=LIFT_SAFE_ABI_LOCAL;
 int64_t valid=rows[1].host_rel;rows[1].host_rel=INT64_MAX;assert(!lift_safe_init(&bad,rows,5,0));rows[1].host_rel=valid;
 assert(lift_partial_init(&state,rows,5,lift_partial_terminal_sink,0));
 for(unsigned i=0;i<16;i++)input.r[i]=0x1234567800000000ull+i;input.r[4]=UINT64_MAX;
 for(unsigned i=0;i<32;i++)for(unsigned j=0;j<16;j++)input.v[i][j]=(unsigned char)(i*7+j);
 fail_io=!strcmp(mode,"io-fail");short_io=!strcmp(mode,"short-write");
 pthread_t worker;assert(!pthread_create(&worker,0,guest_route,mode));
 LiftSafeFrame f;int captured=0;for(int n=0;n<2000;n++){if((captured=lift_partial_snapshot(&f)))break;usleep(1000);}assert(captured);
 assert(f.nzcv==input.flags && f.fpcr==input.fpcr && f.fpsr==input.fpsr);
 assert(f.target==request_target && f.site==0x1008 && f.gpr[4]==UINT64_MAX);assert(!memcmp(f.gpr,input.r,sizeof f.gpr));assert(!memcmp(f.vectors,input.v,sizeof f.vectors));
 assert(lift_partial_stopped());assert(!lift_partial_enter());assert(lift_safe_poll(&state,0)==LIFT_SAFE_PARTIAL);assert(!state.required && !atomic_load(&state.registered));
 LiftSafeFrame changed=f;changed.target=0xdead;lift_partial_capture(&changed);LiftSafeFrame again;assert(lift_partial_snapshot(&again));assert(!memcmp(&f,&again,sizeof f));
 int expected=(fail_io||short_io)?-1:1;assert(lift_partial_service()==expected);fail_io=short_io=0;assert(lift_partial_service()==expected);
 assert(!lift_safe_close_once(&state,forbidden_close,0));assert(!close_called);assert(lift_safe_poll(&state,1)==LIFT_SAFE_PARTIAL);
 if(!strcmp(mode,"watchdog")){setenv("ME1_WAIT_GRAPH_SECONDS","1",1);lift_wg_start();usleep(1200000);pthread_t exit_thread;assert(!pthread_create(&exit_thread,0,blocked_exit,0));usleep(20000);assert(!atomic_load(&real_exit_called));}
 assert(!atomic_load(&unexpected_return));puts("PASS first immutable CPU context, rejected admission, parked route, no teardown");return 0;
}
