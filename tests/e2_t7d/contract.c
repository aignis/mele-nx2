#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
uint8_t *guest;
unsigned me1_trace_budget;
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};
const char filelist_start[1]={0},filelist_end[1]={0};
void me1_memcpy_note(uint64_t n) {(void)n;}
void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c) {(void)a;(void)b;(void)c;}
int me1_math_dispatch(void) {return 0;}
int me1_io_hle(void) {return 0;}
#define STUB(n) uint64_t n(void) {fprintf(stderr,"unexpected " #n "\n");abort();}
STUB(call_guest_cb) STUB(host_sh_call) STUB(me1_gnm_dispatch)
static int mock_slot=-1; static unsigned enters, leaves, yields;
int me1_current_slot(void){return mock_slot;}
void lift_hle_enter(void){enters++;}
void lift_hle_leave(void){leaves++;}
void me1_time_yield(uint64_t x){(void)x;yields++;}
STUB(me1_key_create) STUB(me1_key_get) STUB(me1_key_set) STUB(me1_log) STUB(me1_puts)
STUB(me1_sema_create) STUB(me1_sema_signal) STUB(me1_sema_wait) STUB(me1_thread_create)
STUB(me1_thread_detach) STUB(me1_thread_join) STUB(me1_threads_current_guest_fn)
STUB(me1_yield) STUB(recomp_lookup_guest)
extern uint64_t hle_dispatch(const char *,const uint64_t *);
extern int lift_heap_dispatch(const char *,const uint64_t *,uint64_t *);
extern uint64_t lift_fast_memcpy(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_memmove(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_memset(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_wcscmp(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_heap_malloc(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_heap_free(uint8_t*,uint64_t,uint64_t,uint64_t);
extern unsigned hle_guard_hits;
#define CHECK(c) do{if(!(c)){fprintf(stderr,"FAIL %d %s\n",__LINE__,#c);return 1;}}while(0)
static uint64_t slow(const char *n,uint64_t x,uint64_t y,uint64_t z){uint64_t a[38]={0};a[5]=x;a[4]=y;a[3]=z;return hle_dispatch(n,a);}
static int heap_call(const char *n,uint64_t x,uint64_t *r){uint64_t a[38]={0};a[5]=x;return lift_heap_dispatch(n,a,r);}
int main(void){
 guest=mmap(NULL,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);CHECK(guest!=MAP_FAILED);
 if(getenv("E2_TEST_HEAP_ZERO")) {
  CHECK(setenv("ME1_HEAP_ZERO","1",1)==0);uint64_t p,r;
  CHECK(heap_call("malloc",16,&p) && p);memset(guest+p,0xa5,16);CHECK(heap_call("free",p,&r));
  CHECK(lift_fast_heap_malloc(guest,16,0,0)==UINT64_MAX);CHECK(heap_call("malloc",16,&p));
  for(unsigned i=0;i<16;i++)CHECK(guest[p+i]==0);
  CHECK(setenv("ME1_HEAP_ZERO","0",1)==0);CHECK(lift_fast_heap_malloc(guest,16,0,0)==UINT64_MAX);
  puts("E2_FAST_HEAP_ZERO_PASS");return 0;
 }

 memcpy(guest+0x100,"abcdef",7); CHECK(slow("memcpy",0x200,0x100,7)==0x200); CHECK(lift_fast_memcpy(guest,0x300,0x100,7)==0x300); CHECK(!memcmp(guest+0x200,guest+0x300,7));
 memcpy(guest+0x200,"abcdef",7); memcpy(guest+0x300,"abcdef",7);
 CHECK(slow("memmove",0x201,0x200,5)==0x201); CHECK(lift_fast_memmove(guest,0x301,0x300,5)==0x301); CHECK(!memcmp(guest+0x200,guest+0x300,7));
 memcpy(guest+0x200,"abcdef",7); memcpy(guest+0x300,"abcdef",7);
 CHECK(slow("memmove",0x200,0x201,5)==0x200); CHECK(lift_fast_memmove(guest,0x300,0x301,5)==0x300); CHECK(!memcmp(guest+0x200,guest+0x300,7));
 memcpy(guest+0x300,"abcdef",7); CHECK(lift_fast_memcpy(guest,0x301,0x300,5)==0x301); CHECK(!memcmp(guest+0x300,"aabcde",6));
 CHECK(slow("memset",0x200,0x1a5,8)==0x200); CHECK(lift_fast_memset(guest,0x300,0x1a5,8)==0x300); CHECK(!memcmp(guest+0x200,guest+0x300,8));
 uint64_t edges[][3]={{0xe0000000ULL,0x100,0},{0xdfffffffULL,0x100,2},{0x100,UINT64_MAX,5},{0x100,0x100,UINT64_MAX},{0xdfffffffULL,0x100,0}};
 for(unsigned i=0;i<5;i++) {uint64_t *v=edges[i]; CHECK(slow("memcpy",v[0],v[1],v[2])==lift_fast_memcpy(guest,v[0],v[1],v[2])); CHECK(slow("memmove",v[0],v[1],v[2])==lift_fast_memmove(guest,v[0],v[1],v[2])); CHECK(slow("memset",v[0],v[1],v[2])==lift_fast_memset(guest,v[0],v[1],v[2]));}
 uint16_t cases[][4]={{0,0,0,0},{0x8000,0,0,0},{0xffff,0x8001,0,0},{0x8001,1,0,0}};
 for(unsigned i=0;i<4;i++)for(unsigned j=0;j<4;j++){memcpy(guest+0x100,cases[i],8);memcpy(guest+0x200,cases[j],8);CHECK(slow("wcscmp",0x100,0x200,0)==lift_fast_wcscmp(guest,0x100,0x200,0));}
 unsigned hits=hle_guard_hits; CHECK(lift_fast_wcscmp(guest,0xdfffffff,0x200,0)==0); CHECK(hle_guard_hits==hits+1);
 uint16_t one=1; memcpy(guest+0xdffffffe,&one,2);memcpy(guest+0x200,&one,2);hits=hle_guard_hits;
 CHECK(lift_fast_wcscmp(guest,0xdffffffe,0x200,0)==0);CHECK(hle_guard_hits==hits+1);
 CHECK(lift_fast_heap_malloc(guest,0,0,0)==UINT64_MAX);
 uint64_t p,q,r; CHECK(heap_call("malloc",0,&p) && p); CHECK(heap_call("free",p,&r) && !r);
 q=lift_fast_heap_malloc(guest,0,0,0); CHECK(q==p); CHECK(lift_fast_heap_free(guest,q,0,0)==0);
 CHECK(lift_fast_heap_free(guest,0,0,0)==0); CHECK(lift_fast_heap_free(guest,0x1234,0,0)==UINT64_MAX); CHECK(heap_call("free",0x1234,&r) && r==0);
 extern uint64_t lift_fast_memcmp(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_strlen(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_wcslen(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_threadid(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_timecounter(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_heap_calloc(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_heap_realloc(uint8_t*,uint64_t,uint64_t,uint64_t);
 guest[0x100]=0xff;guest[0x200]=1; CHECK(lift_fast_memcmp(guest,0x100,0x200,1)==254); CHECK(lift_fast_memcmp(guest,0x200,0x100,1)==(uint64_t)-254); CHECK(!lift_fast_memcmp(guest,0x100,0x200,0));
 hits=hle_guard_hits;CHECK(!lift_fast_memcmp(guest,0xe0000000ULL,0x100,0));CHECK(hle_guard_hits==hits+1);
 memcpy(guest+0x100,"hello",6); CHECK(lift_fast_strlen(guest,0x100,0,0)==5); CHECK(lift_fast_strlen(guest,0xe0000000ULL,0,0)==0);guest[0xdfffffffULL]=0;CHECK(lift_fast_strlen(guest,0xdfffffffULL,0,0)==0);
 guest[0xdfffffffULL]=1;CHECK(lift_fast_strlen(guest,0xdfffffffULL,0,0)==UINT64_MAX);
 uint16_t ws[]={65,0x8000,0};memcpy(guest+0x100,ws,sizeof(ws));CHECK(lift_fast_wcslen(guest,0x100,0,0)==2);uint16_t edge=1;memcpy(guest+0xdffffffeULL,&edge,2);CHECK(lift_fast_wcslen(guest,0xdffffffeULL,0,0)==1);
 CHECK(lift_fast_threadid(guest,0,0,0)==0xff); mock_slot=3; CHECK(lift_fast_threadid(guest,0,0,0)==0x103);
 uint64_t tm1=lift_fast_timecounter(guest,0,0,0),tm2=lift_fast_timecounter(guest,0,0,0);CHECK(tm1!=UINT64_MAX && tm2>=tm1 && enters==2 && leaves==2 && yields==2);
 uint64_t cp=lift_fast_heap_calloc(guest,5,9,0);CHECK(cp && cp!=UINT64_MAX);for(unsigned i=0;i<45;i++)CHECK(guest[cp+i]==0);memset(guest+cp,0xa5,45);CHECK(!lift_fast_heap_free(guest,cp,0,0));
 cp=lift_fast_heap_calloc(guest,5,9,0);CHECK(cp && cp!=UINT64_MAX);for(unsigned i=0;i<45;i++)CHECK(guest[cp+i]==0);CHECK(lift_fast_heap_calloc(guest,UINT64_MAX,2,0)==0);
 uint64_t rp=lift_fast_heap_realloc(guest,0,24,0);CHECK(rp && rp!=UINT64_MAX);memcpy(guest+rp,"hello",6);CHECK(lift_fast_heap_realloc(guest,rp,0,0)==rp);
 uint64_t grow=lift_fast_heap_realloc(guest,rp,4096,0);CHECK(grow && grow!=UINT64_MAX && !memcmp(guest+grow,"hello",6));CHECK(lift_fast_heap_realloc(guest,grow,8,0)==grow);CHECK(lift_fast_heap_realloc(guest,0x1234,8,0)==UINT64_MAX);
 puts("E2_TIER2_CONTRACT_PASS"); return 0;
}
