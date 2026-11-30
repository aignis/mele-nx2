#include "lift_savedata.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <sys/stat.h>
static uint8_t g[8192];
static void p32(int p,uint32_t v){memcpy(g+p,&v,4);}static void p64(int p,uint64_t v){memcpy(g+p,&v,8);}static uint32_t r32(int p){uint32_t x;memcpy(&x,g+p,4);return x;}
static uint64_t call(const char*n,uint64_t x,uint64_t y,uint64_t z,uint64_t w){uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;a[2]=w;assert(lift_savedata_hle(n,a,g,sizeof g,&r));return r;}
int main(int argc,char**argv){assert(argc==3);assert(!lift_savedata_set_root(argv[2]));
 assert(call("sceSaveDataMount2",128,256,0,0)==0x809f0001u);assert(!call("sceSaveDataInitialize3",0,0,0,0));assert(call("sceSaveDataMount2",8190,256,0,0)==0x809f0000u);
 strcpy((char*)g+512,"slot_00");p32(128,0x10000001);p64(136,512);p64(144,96);p32(152,argv[1][0]=='w'?0x32:2);
 assert(!call("sceSaveDataMount2",128,256,0,0));assert(!strcmp((char*)g+256,"/savedata0"));assert(r32(284)==(argv[1][0]=='w'));assert(call("sceSaveDataMount2",128,256,0,0)==0x809f0003u);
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
 strcpy((char*)g+1000,"/savedata0/../escape");assert(call("sceKernelOpen",1000,0x602,0,0)==0x8002000du);assert(!call("sceSaveDataUmount",256,0,0,0));assert(call("sceKernelOpen",640,0,0,0)==0x80020002u);
 p32(152,1);assert(!call("sceSaveDataMount2",128,256,0,0));assert(call("sceKernelOpen",640,1,0,0)==0x8002000du);assert(!call("sceSaveDataUmount",256,0,0,0));
 p32(1200,0x10000001);p64(1304,1400);p32(1312,2);assert(!call("sceSaveDataDirNameSearch",1200,1296,0,0));assert(r32(1296)==1 && r32(1316)==1);assert(!strcmp((char*)g+1400,"slot_00"));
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
 assert(!strcmp((char*)g+2600,"slot_00"));assert(r32(2700)==0xa5a5a5a5u);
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
