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
static uint8_t g[8192];
static void p32(int p,uint32_t v){memcpy(g+p,&v,4);}static void p64(int p,uint64_t v){memcpy(g+p,&v,8);}static uint32_t r32(int p){uint32_t x;memcpy(&x,g+p,4);return x;}
static uint64_t call(const char*n,uint64_t x,uint64_t y,uint64_t z,uint64_t w){uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;a[2]=w;assert(lift_savedata_hle(n,a,g,sizeof g,&r));return r;}
int main(int argc,char**argv){assert(argc==3);assert(!lift_savedata_set_root(argv[2]));char app[1024];snprintf(app,sizeof app,"%s/app0",argv[2]);assert(!lift_savedata_set_app_root(app));
 assert(call("sceSaveDataMount2",128,256,0,0)==0x809f0001u);assert(!call("sceSaveDataInitialize3",0,0,0,0));assert(call("sceSaveDataMount2",8190,256,0,0)==0x809f0000u);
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
  uint8_t before[sizeof g];memcpy(before,g,sizeof g);
  assert(lift_savedata_hle(fn[i],a,g,sizeof g,&r)==0);
  assert(r==0xfeedface && !memcmp(before,g,sizeof g));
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
