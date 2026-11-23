/* SPDX-License-Identifier: MIT */
#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <assert.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include "import_map.h"
#include "hle_call.h"
#include "lift_videocore_abi.h"
uint8_t *guest;

int lift_vc_active;
static unsigned invalidations;
static uint64_t invalid_addr;
static size_t invalid_size;
unsigned me1_trace_budget;
const uint8_t toc_blob_start[1]={0},toc_blob_end[1]={0};
const char filelist_start[1]={0},filelist_end[1]={0};
struct slot { uint64_t vaddr; uint32_t type; void (*fn)(void); const char *name; };
const struct slot import_slots[1]={{0}};
const unsigned import_slots_len=0;
struct entry { const char *name; void *fn; };
const struct entry shim_table[1]={{0}};
const unsigned shim_table_len=0;
void lift_vc_invalidate_memory(uint64_t a,size_t n){invalidations++;invalid_addr=a;invalid_size=n;}
int lift_vc_bridge_capture_submit(const char *n,const uint64_t *a,const uint8_t *g,size_t z){(void)n;(void)a;(void)g;(void)z;return 0;}
void lift_vc_bridge_submit_failed(void) { abort(); }
const Me1Import *me1_import_by_entry(uint64_t s){(void)s;return NULL;}
const char *me1_name_for(uint64_t s){switch(s){case 1:return "sceFiosFHOpenSync";case 2:return "sceFiosFHReadSync";case 3:return "sceFiosFHPreadSync";case 4:return "sceFiosFHCloseSync";default:return NULL;}}
void lift_hle_enter(void){} void lift_hle_leave(void){}
int lift_videoout_dispatch(const char *n,const uint64_t *a,uint64_t *r){(void)n;(void)a;(void)r;return 0;}
int lift_equeue_dispatch(const char *n,const uint64_t *a,uint64_t *r){(void)n;(void)a;(void)r;return 0;}
void lift_trace(const char *k,const char *n,uint64_t a,uint64_t b){(void)k;(void)n;(void)a;(void)b;}
void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;}
void me1_memcpy_note(uint64_t n){(void)n;} void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;}
int me1_io_hle(void){return 0;}
void me1_log(const char *s,uint64_t v){(void)s;(void)v;} void me1_puts(const char *s){(void)s;}
int me1_current_slot(void){return 0;} void me1_yield(void){} void me1_time_yield(uint64_t n){(void)n;}
int me1_sema_delete(int n){(void)n;return 0;} void me1_thread_exit(uint64_t n){(void)n;abort();}
#define STUB(n) uint64_t n(void){fprintf(stderr,"unexpected %s\n",#n);abort();}
STUB(call_guest_cb) STUB(me1_gnm_dispatch) STUB(me1_key_create) STUB(me1_key_get) STUB(me1_key_set)
STUB(me1_sema_create) STUB(me1_sema_signal) STUB(me1_sema_wait) STUB(me1_thread_create)
STUB(me1_thread_detach) STUB(me1_thread_join) STUB(me1_threads_current_guest_fn) STUB(recomp_lookup_guest)
int64_t host_sh_call(uint64_t op,uint64_t *b){
 switch(op){
 case 0x01:return open((const char *)(uintptr_t)b[0],O_RDONLY);
 case 0x02:return close((int)b[0]);
 case 0x06:{ssize_t n=read((int)b[0],(void *)(uintptr_t)b[1],(size_t)b[2]);return n<0?-1:(int64_t)(b[2]-(uint64_t)n);}
 case 0x0a:return lseek((int)b[0],(off_t)b[1],SEEK_SET)<0?-1:0;
 case 0x0c:{struct stat st;return fstat((int)b[0],&st)?-1:st.st_size;}
 default:return -1;
 }
}
void host_shim_hit(const void *,uint64_t,LiftHleCall *);
static uint64_t call(uint64_t site,uint64_t rdi,uint64_t rsi,uint64_t rdx,uint64_t rcx,uint64_t r8){
 LiftHleCall call={0};call.args[5]=rdi;call.args[4]=rsi;call.args[3]=rdx;call.args[2]=rcx;call.args[10]=r8;
 host_shim_hit((void *)(uintptr_t)0x1000,site,&call);return call.result.value;
}
int main(void){
 const char *path="e2-fios-real-input.bin"; FILE *f=fopen(path,"wb");assert(f);assert(fwrite("abcdefghi",1,9,f)==9);assert(!fclose(f));
 guest=mmap(NULL,0xe0000000ULL,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 strcpy((char *)guest+0x1000,path);assert(call(1,0,0x1100,0x1000,0,0)==0);
 uint32_t h;memcpy(&h,guest+0x1100,4);assert(h);
 lift_vc_active=1;assert(call(2,0,h,0x40002000,4,0)==4);assert(!memcmp(guest+0x40002000,"abcd",4));assert(invalidations==1 && invalid_addr==0x40002000 && invalid_size==4);
 assert(call(3,0,h,0x40002100,8,6)==3);assert(!memcmp(guest+0x40002100,"ghi",3));assert(invalidations==2 && invalid_addr==0x40002100 && invalid_size==3);
 assert(call(3,0,h,0x2200,2,0)==2);assert(invalidations==2);
 lift_vc_active=0;assert(call(3,0,h,0x2200,2,0)==2);assert(!memcmp(guest+0x2200,"ab",2));assert(invalidations==2);
 assert(call(4,0,h,0,0,0)==0);assert(!unlink(path));puts("VC_REAL_FIOS_INVALIDATION_PASS");
}
