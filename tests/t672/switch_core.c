/* Host kernel adapter for executing the actual Switch-compiled FIOS core under
 * qemu-aarch64. No ME1_FIOS_TEST or ME1_RESOLUTION_FIOS_TEST in that object. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include "../../runtime/switch/source/lift_session.h"
uint8_t *guest;
const unsigned char toc_blob_start[1]={0};
extern const unsigned char toc_blob_end[1] __attribute__((alias("toc_blob_start")));
const char filelist_start[1]={0};
extern const char filelist_end[1] __attribute__((alias("filelist_start")));
static FILE *source;
static unsigned accepted,opens,reads;
int lift_diag_enabled(void){return 0;}
unsigned lift_overlay_resolution_mode(void){return 1;}
void lift_overlay_resolution_result(int ok){accepted=ok;}
void me1_puts(const char *s){(void)s;assert(!lift_diag_enabled());}
void me1_log(const char*s,uint64_t n){(void)s;(void)n;assert(!lift_diag_enabled());}
uint64_t me1_threads_current_guest_fn(void){return 0;}
int64_t nro_sh_call(uint64_t op,uint64_t *a){
 if(op==1){assert(!strcmp((char *)(uintptr_t)a[0],"sdmc:/me1/ME1/BioGame/CookedOrbis/Coalesced_INT.bin"));++opens;rewind(source);return 3;}
 assert(a[0]==3);
 if(op==2)return 0;
 if(op==12){long pos=ftell(source);assert(!fseek(source,0,SEEK_END));long n=ftell(source);assert(!fseek(source,pos,SEEK_SET));return n;}
 if(op==10)return fseek(source,(long)a[1],SEEK_SET);
 if(op==6){++reads;return a[2]-fread((void *)(uintptr_t)a[1],1,a[2],source);}
 abort();
}
extern int64_t t672_size(const char*);
extern int t672_open(const char*);
extern uint64_t t672_read(int,uint64_t,uint64_t,uint64_t);
extern void t672_close(int);
int main(int argc,char **argv){
 assert(argc==5);source=fopen(argv[1],"rb");assert(source);
 assert(lift_session_reserve(argv[3],"00000000000000000000000000000672",4,5));
 char path[512];snprintf(path,sizeof path,"%s/t8-telemetry.log",lift_session_directory());assert(lift_session_attach_path(path));
 assert(freopen("/dev/null","w",stdout));assert(!lift_diag_enabled());
 guest=mmap(NULL,3584ull*1024*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);
 const char *name="/app0/BioGame/CookedOrbis/Coalesced_INT.bin";
 if(atoi(argv[4])){assert(t672_size(name)==-1);assert(!accepted);assert(t672_open(name)<0);return 0;}
 FILE *expected=fopen(argv[2],"rb");assert(expected);fseek(expected,0,SEEK_END);size_t n=ftell(expected);rewind(expected);
 assert(t672_size(name)==(int64_t)n);int h=t672_open(name);assert(h>0&&accepted);uint8_t buf[2048];
 for(uint64_t pos=0;pos<n;){size_t take=n-pos;if(take>sizeof buf)take=sizeof buf;assert(fread(buf,1,take,expected)==take);assert(t672_read(h,pos,512,take)==take);assert(!memcmp(guest+512,buf,take));pos+=take;}
 assert(t672_read(h,n,512,1)==0);t672_close(h);assert(opens==1&&reads>0);fclose(expected);fclose(source);return 0;
}
