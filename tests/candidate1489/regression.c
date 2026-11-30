#include "lift_savedata.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <stdint.h>
#include <sys/stat.h>
#include <unistd.h>
#include <errno.h>
#include <stdlib.h>
#include <utime.h>
static uint8_t g[2*1024*1024];
static int fail_commit,fail_write,fail_sync,reject_existing;
int __real_rename(const char*,const char*);ssize_t __real_write(int,const void*,size_t);int __real_fsync(int);
int __wrap_rename(const char*a,const char*b){struct stat st;
 if(fail_commit&&strstr(a,".tmp")){fail_commit=0;errno=EIO;return -1;}
 if(!stat(b,&st)){++reject_existing;errno=EEXIST;return -1;}return __real_rename(a,b);}
ssize_t __wrap_write(int f,const void*p,size_t n){if(fail_write){errno=ENOSPC;return -1;}return __real_write(f,p,n);}
int __wrap_fsync(int f){if(fail_sync){errno=EIO;return -1;}return __real_fsync(f);}
static void p32(int p,uint32_t v){memcpy(g+p,&v,4);}static void p64(int p,uint64_t v){memcpy(g+p,&v,8);}static uint32_t r32(int p){uint32_t x;memcpy(&x,g+p,4);return x;}static uint64_t r64(int p){uint64_t x;memcpy(&x,g+p,8);return x;}
static uint64_t call(const char*n,uint64_t x,uint64_t y,uint64_t z,uint64_t w){uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;a[2]=w;assert(lift_savedata_hle(n,a,g,sizeof g,&r));if(r==0x809f0000u||r==0x809f0007u)fprintf(stderr,"%s result=0x%08llx\n",n,(unsigned long long)r);return r;}
static void search(unsigned key,unsigned order,unsigned cap){
 memset(g+1200,0,64);memset(g+1300,0,56);p32(1200,1);p32(1224,key);p32(1228,order);
 p64(1308,8192);p32(1316,cap);p64(1324,65536);p64(1332,1500000);
 memset(g+1500000,0xa5,48*1024);
 assert(!call("sceSaveDataDirNameSearch",1200,1300,0,0));
}
static void checkfile(const char*root,const char*name,const char*expect,size_t n){char p[2048];snprintf(p,sizeof p,"%s/1/GamerProfile/sce_sys/%s",root,name);FILE*f=fopen(p,"rb");assert(f);char b[512];assert(n<=sizeof b&&fread(b,1,sizeof b,f)==n&&!memcmp(b,expect,n));assert(!fclose(f));}
int main(int argc,char**argv){assert(argc==3);assert(!lift_savedata_set_root(argv[2]));assert(!call("sceSaveDataInitialize3",0,0,0,0));
 strcpy((char*)g+512,"GamerProfile");p32(128,1);p64(136,512);p64(144,96);p32(152,argv[1][0]=='r'?1:0x32);
 if(argv[1][0]=='s'){search(3,1,1024);assert(!r32(1300)&&!r32(1320));puts("PASS real static search ABI: key=MTIME, DESC, capacity=1024, params and infos");return 0;}
 if(argv[1][0]=='t'){
  const char*names[]={"A","B","C"};int users[]={30,-1,10},times[]={30,10,20};
  for(int i=0;i<3;i++){
   strcpy((char*)g+512,names[i]);p64(144,96+32*i);assert(!call("sceSaveDataMount2",128,256,0,0));
   p32(3500,users[i]);assert(!call("sceSaveDataSetParam",256,4,3500,4));assert(!call("sceSaveDataUmount",256,0,0,0));
   char file[2048];snprintf(file,sizeof file,"%s/1/%s/sce_sys/param.sfo",argv[2],names[i]);struct utimbuf t={times[i],times[i]};assert(!utime(file,&t));
  }
  for(unsigned k=0;k<=5;k++){if(k==4)continue;for(unsigned o=0;o<2;o++){
   search(k,o,1024);assert(r32(1300)==3&&r32(1320)==3);
   const char*expected=(k==1||k==3)?"BCA":"ABC";
   for(int i=0;i<3;i++){int j=o?2-i:i;assert(g[8192+32*i]==expected[j]);assert(r64(1500000+48*i)>=96);}
   search(k,o,1);assert(r32(1300)==3&&r32(1320)==1&&g[8192]==expected[o?2:0]);
  }}puts("PASS multi-save sorting, signed USER_PARAM, MTIME, blocks/freeBlocks, ASC/DESC and truncated results");return 0;
 }
 assert(!call("sceSaveDataMount2",128,256,0,0));
 if(argv[1][0]=='i'){
  strcpy((char*)g+700,"icon bytes");p64(3100,700);p64(3108,10);p64(3116,10);
  for(int j=0;j<3;j++)assert(!call("sceSaveDataSaveIcon",256,3100,0,0));
  checkfile(argv[2],"icon0.png","icon bytes",10);assert(!call("sceSaveDataUmount",256,0,0,0));
  puts("PASS icon-only replacement independent of SetParam/profile");return 0;
 }
 if(argv[1][0]=='w'){
  for(int i=1;i<=3;i++){
   memset(g+3500,0,1328);snprintf((char*)g+3500,128,"Profile update %d",i);strcpy((char*)g+3628,"PSF metadata");p32(4780,i);
   assert(!call("sceSaveDataSetParam",256,0,3500,1328));
   snprintf((char*)g+700,128,"ICON revision %d",i);p64(3100,700);p64(3108,64);p64(3116,strlen((char*)g+700));
   assert(!call("sceSaveDataSaveIcon",256,3100,0,0));
   checkfile(argv[2],"icon0.png",(char*)g+700,strlen((char*)g+700));
   strcpy((char*)g+640,"/savedata0/GamerProfile.ps4sav");uint64_t fd=call("sceKernelOpen",640,0x601,0,0);assert(fd==0x145800);
   snprintf((char*)g+900,128,"PROFILE bytes %d",i);assert(call("sceKernelWrite",fd,900,15,0)==15);assert(!call("sceKernelClose",fd,0,0,0));
  }
  /* Failed commit must report error, restore previous file and retain cache. */
  strcpy((char*)g+700,"failed metadata");
#ifdef __SWITCH__
  fail_commit=1;assert(call("sceSaveDataSetParam",256,1,700,16)==0x809f000bu);
  fail_commit=1;assert(call("sceSaveDataSaveIcon",256,3100,0,0)==0x809f000bu);
#endif
  fail_write=1;assert(call("sceSaveDataSetParam",256,1,700,16)==0x809f000au);fail_write=0;
  fail_sync=1;assert(call("sceSaveDataSetParam",256,1,700,16)==0x809f000bu);fail_sync=0;
  assert(!call("sceSaveDataGetParam",256,1,700,128));assert(!strcmp((char*)g+700,"Profile update 3"));
  checkfile(argv[2],"icon0.png","ICON revision 3",15);
 }else{
  assert(!call("sceSaveDataGetParam",256,0,3500,1328));assert(!strcmp((char*)g+3500,"Profile update 3")&&r32(4780)==3);
  strcpy((char*)g+640,"/savedata0/GamerProfile.ps4sav");uint64_t fd=call("sceKernelOpen",640,0,0,0);assert(fd==0x145800);assert(call("sceKernelRead",fd,900,128,0)==15);assert(!memcmp(g+900,"PROFILE bytes 3",15));assert(!call("sceKernelClose",fd,0,0,0));
  checkfile(argv[2],"icon0.png","ICON revision 3",15);
  assert(call("sceSaveDataSetParam",256,0,3500,1328)==0x809f000du);assert(call("sceSaveDataSaveIcon",256,3100,0,0)==0x809f000du);
 }
 assert(!call("sceSaveDataUmount",256,0,0,0));
 search(3,1,1024);assert(r32(1300)==1&&r32(1320)==1&&!strcmp((char*)g+8192,"GamerProfile"));assert(!strcmp((char*)g+65536,"Profile update 3"));assert(r64(1500000)==96&&r64(1500008)<=96);for(int i=16;i<48;i++)assert(g[1500000+i]==0xa5);
 for(unsigned k=0;k<=5;k++){if(k==4)continue;for(unsigned o=0;o<2;o++){search(k,o,0);assert(r32(1300)==1&&!r32(1320));search(k,o,1024);assert(r32(1320)==1);}}
 p64(1216,512);strcpy((char*)g+512,"gamer%_rofile");assert(!call("sceSaveDataDirNameSearch",1200,1300,0,0)&&r32(1300)==1);
 p64(1332,sizeof g-10);assert(call("sceSaveDataDirNameSearch",1200,1300,0,0)==0x809f0000u);
 assert(!reject_existing);puts("PASS repeated PSF/icon/profile updates, rollback, ENOSPC/fsync, search infos, remount persistence; profile/PSF/icon bytes checked separately");}
