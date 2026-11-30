#include "lift_savedata.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
static uint8_t g[2*1024*1024];
static void p32(int p,uint32_t v){memcpy(g+p,&v,4);}static void p64(int p,uint64_t v){memcpy(g+p,&v,8);}static uint32_t r32(int p){uint32_t x;memcpy(&x,g+p,4);return x;}
static uint64_t call(const char*n,uint64_t x,uint64_t y,uint64_t z,uint64_t w){uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;a[2]=w;assert(lift_savedata_hle(n,a,g,sizeof g,&r));printf("%s result=0x%llx\n",n,(unsigned long long)r);return r;}
static void dump(const char*root,const char*name,const void*p,size_t n){char out[2048];assert(snprintf(out,sizeof out,"%s/%s",root,name)<(int)sizeof out);FILE*f=fopen(out,"wb");assert(f&&fwrite(p,1,n,f)==n&&!fclose(f));}
static void readfile(const char*root,const char*name,const char*out,const char*folder){
 char path[2048];assert(snprintf(path,sizeof path,"%s/268435457/M1.GamerProfile/%s",root,name)<(int)sizeof path);
 FILE*f=fopen(path,"rb");assert(f&& !fseek(f,0,SEEK_END));long len=ftell(f);assert(len>0&&len<512000);rewind(f);uint8_t*expected=malloc(len);assert(expected&&fread(expected,1,len,f)==(size_t)len&&!fclose(f));
 assert(snprintf((char*)g+1000,512,"/savedata0/%s",name)<512);uint64_t fd=call("sceKernelOpen",1000,0,0,0);assert(fd>=0x145800&&fd<0x145840);
 size_t pos=0;while(pos<(size_t)len){size_t chunk=(size_t)len-pos;if(chunk>4093)chunk=4093;uint64_t n=call("sceKernelRead",fd,30000+pos,chunk,0);assert(n==chunk&&!memcmp(g+30000+pos,expected+pos,n));pos+=n;}
 assert(!call("sceKernelRead",fd,30000+pos,1,0));
 assert(!call("sceKernelLseek",fd,0,0,0));assert(call("sceKernelRead",fd,550000,32,0)==32&&!memcmp(g+550000,expected,32));
 assert(!call("sceKernelClose",fd,0,0,0));dump(folder,out,g+30000,pos);free(expected);
 printf("CONTENT identical file=%s bytes=%zu eof=0 seek_read=PASS\n",name,pos);
}
int main(int argc,char**argv){assert(argc==3);assert(!lift_savedata_set_root(argv[1]));assert(!call("sceSaveDataInitialize3",0,0,0,0));
 p32(1200,268435457);p32(1224,3);p32(1228,1);p64(1308,8192);p32(1316,1024);p64(1324,65536);p64(1332,1500000);
 assert(!call("sceSaveDataDirNameSearch",1200,1300,0,0));assert(r32(1300)==1&&r32(1320)==1&&!strcmp((char*)g+8192,"M1.GamerProfile"));
 dump(argv[2],"search-param.bin",g+65536,1328);dump(argv[2],"search-info.bin",g+1500000,48);
 strcpy((char*)g+512,"m1.gamer%");p64(1216,512);assert(!call("sceSaveDataDirNameSearch",1200,1300,0,0)&&r32(1300)==1);strcpy((char*)g+512,"missing%");assert(!call("sceSaveDataDirNameSearch",1200,1300,0,0)&&!r32(1300));
 strcpy((char*)g+512,"M1.GamerProfile");p32(128,268435457);p64(136,512);p64(144,96);p32(152,1);
 for(int pass=0;pass<2;pass++){
  assert(!call("sceSaveDataMount2",128,256,0,0));assert(!strcmp((char*)g+256,"/savedata0"));assert(!call("sceSaveDataGetParam",256,0,4000,1328));dump(argv[2],"mounted-param.bin",g+4000,1328);
  readfile(argv[1],"GamerProfile.ps4sav","profile-readback.bin",argv[2]);
  readfile(argv[1],"sce_sys/param.sfo","psf-readback.bin",argv[2]);
  readfile(argv[1],"sce_sys/icon0.png","icon-readback.bin",argv[2]);
  strcpy((char*)g+1000,"/savedata0/GamerProfile.ps4sav");assert(call("sceKernelOpen",1000,1,0,0)==0x8002000du);
  assert(call("sceSaveDataSetParam",256,0,4000,1328)==0x809f000du);p64(2000,30000);p64(2008,32);p64(2016,32);assert(call("sceSaveDataSaveIcon",256,2000,0,0)==0x809f000du);
  assert(!call("sceSaveDataUmount",256,0,0,0));
 }
 assert(!call("sceSaveDataTerminate",0,0,0,0));puts("PASS real snapshot: discovery, metadata, RO mount, all bytes/EOF/seek, remount and write denial; guest deserializer not called");
}
