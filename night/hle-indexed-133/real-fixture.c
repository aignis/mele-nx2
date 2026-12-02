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
#include <pthread.h>
#include <stdatomic.h>
#include <sched.h>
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
const struct entry shim_table[2]={{"abs",(void*)0x2000},{"strlen",(void*)0x3000}};
const unsigned shim_table_len=2;
void lift_vc_invalidate_memory(uint64_t a,size_t n){invalidations++;invalid_addr=a;invalid_size=n;}
int lift_vc_bridge_capture_submit(const char *n,const uint64_t *a,const uint8_t *g,size_t z){(void)n;(void)a;(void)g;(void)z;return 0;}
void lift_vc_bridge_submit_failed(void) { abort(); }
const Me1Import *me1_import_by_entry(uint64_t s){(void)s;return NULL;}
const char *me1_name_for(uint64_t s){switch(s){case 0x1030:return "abs";case 0x1040:return "sceUnknownIndexedTest";case 0x11010:return "strlen";case 0x1000:return "wcslen";case 0x1010:return "wcscpy";case 0x1020:return "strncpy";default:return 0;}}
const Me1Import me1_import_map[]={{.guest_entry=0x1000,.resolved_name="abs"},{.guest_entry=0x1010,.resolved_name="memset"}};
const size_t me1_import_map_count=2;
static int reenter,nested;
static uint64_t bridge_call(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
void lift_trace(const char *k,const char *n,uint64_t a,uint64_t b){
 (void)k;(void)n;(void)a;(void)b;
 if(reenter){reenter=0;assert(bridge_call(0x11010,0x2100,0,0,0,0)==5);nested++;}
}
void lift_trace_hle(const char *n,uint64_t s,const uint64_t *a,uint64_t r){(void)n;(void)s;(void)a;(void)r;}
void me1_memcpy_note(uint64_t n){(void)n;} void me1_heapwatch_memcpy(uint64_t a,uint64_t b,uint64_t c){(void)a;(void)b;(void)c;}
int me1_io_hle(void){return 0;}
void me1_log(const char *s,uint64_t v){(void)s;(void)v;} void me1_puts(const char *s){(void)s;}
void lift_hle_enter(void){} void lift_hle_leave(void){}
int lift_videoout_dispatch(const char*n,const uint64_t*a,uint64_t*r){return 0;}
int lift_equeue_dispatch(const char*n,const uint64_t*a,uint64_t*r){return 0;}
static _Thread_local int slot=-1;
int me1_current_slot(void){return slot;} int me1_wait_concurrent(void){return 1;} void me1_yield(void){sched_yield();} void me1_time_yield(uint64_t n){(void)n;}
int me1_sema_delete(int n){(void)n;return 0;} void me1_thread_exit(uint64_t n){(void)n;abort();}
#define STUB(n) uint64_t n(void){fprintf(stderr,"unexpected %s\n",#n);abort();}
STUB(call_guest_cb) int me1_gnm_dispatch(const char*n,const uint64_t*a,uint64_t*r){return 0;} STUB(me1_key_create) STUB(me1_key_get) STUB(me1_key_set)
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
static uint64_t bridge_call(uint64_t site,uint64_t rdi,uint64_t rsi,uint64_t rdx,uint64_t rcx,uint64_t r8){
 LiftHleCall call={0};call.args[5]=rdi;call.args[4]=rsi;call.args[3]=rdx;call.args[2]=rcx;call.args[10]=r8;
 host_shim_hit((void *)(uintptr_t)0x1000,site,&call);return call.result.value;
}



#include "lift_savedata.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
#include <errno.h>
#include <stdlib.h>
static int fail_write,fail_sync;
ssize_t __real_write(int,const void*,size_t);int __real_fsync(int);
ssize_t __wrap_write(int fd,const void*p,size_t n){if(fail_write){errno=ENOSPC;return -1;}return __real_write(fd,p,n);}
int __wrap_fsync(int fd){if(fail_sync){errno=EIO;return -1;}return __real_fsync(fd);}
#define g guest
static void p32(int p,uint32_t v){memcpy(g+p,&v,4);}static void p64(int p,uint64_t v){memcpy(g+p,&v,8);}static uint32_t r32(int p){uint32_t x;memcpy(&x,g+p,4);return x;}
static uint64_t call(const char*n,uint64_t x,uint64_t y,uint64_t z,uint64_t w){uint64_t a[38]={0};a[5]=x;a[4]=y;a[3]=z;a[2]=w;LiftHleResult result={0};return hle_dispatch_frame(n,a,&result);}

int main(int argc,char**argv){guest=mmap(NULL,3584ull*1024*1024,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);assert(guest!=MAP_FAILED);assert(argc==3);assert(!lift_savedata_set_root(argv[2]));char app[1024];snprintf(app,sizeof app,"%s/app0",argv[2]);assert(!lift_savedata_set_app_root(app));
 assert(call("sceSaveDataMount2",128,256,0,0)==0x809f0001u);assert(!call("sceSaveDataInitialize3",0,0,0,0));assert(call("sceSaveDataMount2",3584ull*1024*1024-2,256,0,0)==0x809f0000u);
 strcpy((char*)g+512,"slot_00");p32(128,0x10000001);p64(136,512);p64(144,96);p32(152,argv[1][0]=='r'?1:0x32);
 if(argv[1][0]=='e'){
  // Source icon is a directory: Mount2 must fail and leave the save unmounted.
  p32(152,0x32);assert(call("sceSaveDataMount2",128,256,0,0)==0x809f000bu);
  char source[2048];snprintf(source,sizeof source,"%s/sce_sys/save_data.png",app);assert(!rmdir(source));
  // Upstream permits absent source icon. A failed earlier copy must not commit PSF.
  assert(!call("sceSaveDataMount2",128,256,0,0));assert(r32(284)==1);
  strcpy((char*)g+700,"failed metadata update");
  fail_write=1;assert(call("sceSaveDataSetParam",256,1,700,23)==0x809f000au);fail_write=0;
  assert(!call("sceSaveDataGetParam",256,1,900,128));assert(!strcmp((char*)g+900,"Saved Data"));
  fail_sync=1;assert(call("sceSaveDataSetParam",256,1,700,23)==0x809f000bu);fail_sync=0;
  assert(!call("sceSaveDataGetParam",256,1,900,128));assert(!strcmp((char*)g+900,"Saved Data"));
  p64(3100,700);p64(3108,23);p64(3116,23);fail_write=1;
  assert(call("sceSaveDataSaveIcon",256,3100,0,0)==0x809f000au);fail_write=0;
  assert(!call("sceSaveDataUmount",256,0,0,0));
  // Broken persisted PSF cannot produce a successful mount.
  char file[2048];snprintf(file,sizeof file,"%s/268435457/slot_00/sce_sys/param.sfo",argv[2]);FILE*f=fopen(file,"wb");assert(f);assert(fwrite("bad",1,3,f)==3);assert(!fclose(f));
  p32(152,2);assert(call("sceSaveDataMount2",128,256,0,0)==0x809f000fu);
  assert(!call("sceSaveDataTerminate",0,0,0,0));puts("PASS COPY_ICON failure/absence, ENOSPC, fsync failure, cached metadata unchanged, broken PSF");return 0;
 }
 assert(!call("sceSaveDataMount2",128,256,0,0));assert(!strcmp((char*)g+256,"/savedata0"));assert(r32(284)==(argv[1][0]=='w'));assert(call("sceSaveDataMount2",128,256,0,0)==0x809f0003u);
 // Upstream OrbisSaveDataParam offsets and sizes: strings 128/128/1024,
 // userParam@1280, mtime@1288, reserved[32], sizeof 1328.
 assert(!call("sceSaveDataGetParam",256,0,3500,1328));
 assert(!strcmp((char*)g+3500,argv[1][0]=='w'?"Saved Data":"Commander"));
 if(argv[1][0]=='w'){
  char auto_path[1024];snprintf(auto_path,sizeof auto_path,"%s/268435457/slot_00/sce_sys/icon0.png",argv[2]);
  FILE*automatic=fopen(auto_path,"rb"),*expected;char source[2048];snprintf(source,sizeof source,"%s/sce_sys/save_data.png",app);expected=fopen(source,"rb");assert(automatic&&expected);
  int ac,ec;do{ac=fgetc(automatic);ec=fgetc(expected);assert(ac==ec);}while(ac!=EOF);assert(!ferror(automatic)&&!ferror(expected));fclose(automatic);fclose(expected);
  memset(g+3500,0,1328);strcpy((char*)g+3500,"Commander");strcpy((char*)g+3628,"Normandy");strcpy((char*)g+3756,"Static kernel path");p32(4780,0x12345678);
  assert(!call("sceSaveDataSetParam",256,0,3500,1328));
 }else{assert(!strcmp((char*)g+3628,"Normandy"));assert(!strcmp((char*)g+3756,"Static kernel path"));assert(r32(4780)==0x12345678);p32(5000,0x12345678);assert(call("sceSaveDataSetParam",256,4,5000,4)==(argv[1][0]=='r'?0x809f000du:0));}
 memset(g+5000,'x',128);assert(call("sceSaveDataSetParam",256,1,5000,128)==(argv[1][0]=='r'?0x809f000du:0x809f0000u));
 assert(call("sceSaveDataGetParam",256,0,3500,1327)==0x809f0000u);
 strcpy((char*)g+640,"/savedata0/save.bin");strcpy((char*)g+700,"persisted across a new process");uint64_t fd=call("sceKernelOpen",640,argv[1][0]=='w'?0x601:0,0,0);assert(fd>=0x145800&&fd<0x145840);assert(call("sceSaveDataUmount",256,0,0,0)==0x809f0003u);
 if(argv[1][0]=='w')assert(call("sceKernelWrite",fd,700,30,0)==30);else{assert(call("sceKernelRead",fd,900,30,0)==30);assert(!memcmp(g+700,g+900,30));}
 // T1462: neither FIOS paths nor guessed FIOS handles enter this provider.
 const char*fn[]={"sceFiosFHOpenSync","sceFiosFHReadSync","sceFiosFHWriteSync","sceFiosFHPreadSync","sceFiosFHPwriteSync","sceFiosFHCloseSync","sceFiosFHSeek","sceFiosFHTell","sceFiosFHGetSize","sceFiosDeleteSync"};
 for(unsigned i=0;i<sizeof(fn)/sizeof(fn[0]);i++){
  uint64_t a[38]={0},r=0xfeedface;a[5]=fd;a[4]=fd;a[3]=640;a[2]=30;
  uint8_t before[8192];memcpy(before,g,8192);
  assert(lift_savedata_hle(fn[i],a,g,8192,&r)==0);
  assert(r==0xfeedface && !memcmp(before,g,8192));
 }
 if(argv[1][0]=='w'){
  p64(3100,700);p64(3108,30);p64(3116,30);
  assert(!call("sceSaveDataSaveIcon",256,3100,0,0));
 }
 assert(!call("sceKernelClose",fd,0,0,0));assert(call("sceKernelRead",fd,900,1,0)==0x80020009u);
 // List through SaveData before the initial mounted save is unmounted.
 p32(1200,0x10000001);p64(1304,1400);p32(1312,2);
 assert(!call("sceSaveDataDirNameSearch",1200,1296,0,0));
 assert(r32(1296)==1 && r32(1316)==1 && !strcmp((char*)g+1400,"slot_00"));
 strcpy((char*)g+1000,"/savedata0/../escape");assert(call("sceKernelOpen",1000,0x602,0,0)==0x8002000du);assert(!call("sceSaveDataUmount",256,0,0,0));assert(call("sceKernelOpen",640,0,0,0)==0x80020002u);
 p32(152,1);assert(!call("sceSaveDataMount2",128,256,0,0));assert(call("sceKernelOpen",640,1,0,0)==0x8002000du);assert(call("sceSaveDataSetParam",256,4,700,4)==0x809f000du);assert(!call("sceSaveDataUmount",256,0,0,0));
 p32(1200,0x10000001);p64(1304,1400);p32(1312,2);assert(!call("sceSaveDataDirNameSearch",1200,1296,0,0));assert(r32(1296)==1 && r32(1316)==1);assert(!strcmp((char*)g+1400,"slot_00"));p64(1320,5200);assert(!call("sceSaveDataDirNameSearch",1200,1296,0,0));assert(!strcmp((char*)g+5200,"Commander"));p64(1320,0);
 p32(152,6);assert(call("sceSaveDataMount2",128,256,0,0)==0x809f0007u);strcpy((char*)g+512,"absent");p32(152,2);assert(call("sceSaveDataMount2",128,256,0,0)==0x809f0008u);
 if(argv[1][0]=='r'){
  p32(152,1);strcpy((char*)g+512,"slot_00");assert(!call("sceSaveDataMount2",128,256,0,0));
  strcpy((char*)g+3200,"/savedata0/sce_sys/icon0.png");uint64_t iconfd=call("sceKernelOpen",3200,0,0,0);
  assert(iconfd>=0x145800&&iconfd<0x145840);assert(call("sceKernelRead",iconfd,3300,30,0)==30);assert(!memcmp(g+700,g+3300,30));
  assert(!call("sceKernelClose",iconfd,0,0,0));assert(!call("sceSaveDataUmount",256,0,0,0));
 }
 // Dialogs require an explicit backend response and preserve caller result pointers.
 assert(call("sceSaveDataDialogGetResult",2000,0,0,0)==0x80b80005u);
 assert(!call("sceSaveDataDialogInitialize",0,0,0,0));
 assert(call("sceSaveDataDialogInitialize",0,0,0,0)==0x80b80004u);
 p64(1600,48);p32(1648,152);p32(1652,1);p32(1656,2);p64(1672,2400);p32(2400,0x10000001);p64(1712,0x1234);
 assert(!call("sceSaveDataDialogOpen",1600,0,0,0));
 assert(call("sceSaveDataDialogGetStatus",0,0,0,0)==2);
 assert(call("sceSaveDataDialogUpdateStatus",0,0,0,0)==2);
 assert(call("sceSaveDataDialogGetResult",2000,0,0,0)==0x80b80005u);
 assert(lift_savedata_dialog_respond(1,"absent",0)==-1);
 assert(lift_savedata_dialog_respond(1,"../escape",0)==-1);
 assert(!lift_savedata_dialog_respond(1,"slot_00",0));
 p64(2016,2600);p64(2024,2700);memset(g+2700,0xa5,32);
 assert(!call("sceSaveDataDialogGetResult",2000,0,0,0));
 assert(r32(2000)==1 && r32(2004)==0 && r32(2008)==1);
 assert(!strcmp((char*)g+2600,"slot_00"));assert(!strcmp((char*)g+2700,"Commander"));
 assert(!call("sceSaveDataDialogOpen",1600,0,0,0));assert(!lift_savedata_dialog_respond(0,NULL,1));
 assert(!call("sceSaveDataDialogGetResult",2000,0,0,0));assert(r32(2004)==1 && !g[2600]);
 p32(1652,5);p64(1704,2800);assert(!call("sceSaveDataDialogOpen",1600,0,0,0));
 assert(call("sceSaveDataDialogUpdateStatus",0,0,0,0)==2);
 assert(!call("sceSaveDataDialogProgressBarSetValue",0,25,0,0));
 assert(call("sceSaveDataDialogProgressBarInc",0,101,0,0)==0x80b8000au);
 assert(!call("sceSaveDataDialogClose",0,0,0,0));assert(call("sceSaveDataDialogGetStatus",0,0,0,0)==3);
 assert(!call("sceSaveDataDialogTerminate",0,0,0,0));
 // PC filesystem links must never redirect /savedata0 outside its mounted directory.
 p32(152,2);strcpy((char*)g+512,"slot_00");assert(!call("sceSaveDataMount2",128,256,0,0));
 char outside[1024],link[1024];snprintf(outside,sizeof outside,"%s/outside.bin",argv[2]);
 FILE*f=fopen(outside,"wb");assert(f);assert(fwrite("unchanged",1,9,f)==9);assert(!fclose(f));
 snprintf(link,sizeof link,"%s/268435457/slot_00/link.bin",argv[2]);unlink(link);assert(!symlink(outside,link));
 strcpy((char*)g+3000,"/savedata0/link.bin");assert(call("sceKernelOpen",3000,0x602,0,0)==0x8002000du);
 snprintf(link,sizeof link,"%s/268435457/slot_00/nested",argv[2]);unlink(link);assert(!symlink(argv[2],link));
 strcpy((char*)g+3000,"/savedata0/nested/outside.bin");assert(call("sceKernelOpen",3000,0x602,0,0)==0x8002000du);
 f=fopen(outside,"rb");assert(f);char sentinel[9];assert(fread(sentinel,1,9,f)==9);assert(!memcmp(sentinel,"unchanged",9));fclose(f);
 assert(!call("sceSaveDataUmount",256,0,0,0));
 assert(call("sceSaveDataSaveIcon",256,0,0,0)==0x809f0000u);assert(!call("sceSaveDataTerminate",0,0,0,0));puts("PASS SaveData + guest /savedata0 kernel I/O, persistence, search, errors, dialog lifecycle");}
