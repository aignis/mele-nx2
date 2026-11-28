// Real dispatcher and handle table; only file bytes are fixture data.
#include "../../runtime/bare/libc_shims.c"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
uint8_t guest[4096];
int me1_math_dispatch_frame(const char* name,const uint64_t* a,uint64_t* out,uint64_t size,LiftHleResult* result){(void)name;(void)a;(void)out;(void)size;(void)result;return 0;}
void me1_memcpy_note(uint64_t n){(void)n;}
extern int t537_bink_active(void);
static uint64_t call(const char* name,uint64_t h,uint64_t buf,uint64_t len,uint64_t pos){
 uint64_t a[12]={0};a[4]=h;a[3]=buf;a[2]=len;a[10]=pos;return hle_dispatch(name,a);
}
static unsigned open_file(const char* name){strcpy((char*)guest+32,name);assert(!call("sceFiosFHOpenSync",16,32,0,0));return *(uint32_t*)(guest+16);}
int main(){
 fios_init_table();fios_files[1]=(fios_file){"intro.BIK",(const uint8_t*)"data",4};fios_files[2]=(fios_file){"test.txt",(const uint8_t*)"data",4};fios_nfiles=3;
 unsigned h=open_file("/app0/intro.BIK");assert(h&&!t537_bink_active());
 assert(call("sceFiosFHReadSync",h,128,0,0)==0&&!t537_bink_active());
 assert(call("sceFiosFHPreadSync",h,128,4,100)==0&&!t537_bink_active());
 assert(call("sceFiosFHPreadSync",h,128,4,0)==4&&t537_bink_active());
 assert(call("sceFiosFHPreadSync",h,128,4,0)==4&&t537_bink_active());
 unsigned h2=open_file("/app0/intro.BIK");assert(call("sceFiosFHReadSync",h2,128,4,0)==4);
 assert(!call("sceFiosFHCloseSync",h,0,0,0)&&t537_bink_active());
 assert(!call("sceFiosFHCloseSync",h2,0,0,0)&&!t537_bink_active());
 assert(!call("sceFiosFHCloseSync",h2,0,0,0)&&!t537_bink_active());
 unsigned reuse=open_file("/app0/test.txt");assert(reuse==h&&call("sceFiosFHReadSync",reuse,128,4,0)==4&&!t537_bink_active());
 assert(!call("sceFiosFHCloseSync",reuse,0,0,0));puts("T63 REAL FIOS PASS open read pread EOF zero close invalid reuse");
}

/* Unrelated AArch64 guest subsystems must never be entered by this FIOS test. */
int me1_gnm_dispatch(const char* n,const uint64_t* a,uint64_t* r){(void)n;(void)a;(void)r;return 0;}
void me1_heapwatch_memcpy(uint64_t d,uint64_t s,uint64_t n){(void)d;(void)s;(void)n;abort();}
void* recomp_lookup_guest(uint64_t x){(void)x;abort();}
uint64_t call_guest_cb(void* f,uint64_t a,uint64_t b,uint64_t c,uint64_t d,uint64_t e,uint64_t g){(void)f;(void)a;(void)b;(void)c;(void)d;(void)e;(void)g;abort();}
