#include "lift_savedata.h"
#include <stdio.h>
#include <stdint.h>
#include <string.h>
static uint8_t g[131072];
static void p32(int p,uint32_t v){memcpy(g+p,&v,4);}static void p64(int p,uint64_t v){memcpy(g+p,&v,8);}static uint32_t r32(int p){uint32_t v;memcpy(&v,g+p,4);return v;}
static uint64_t call(const char*n,uint64_t x,uint64_t y){uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;int h=lift_savedata_hle(n,a,g,sizeof g,&r);return h?r:~0ull;}
int main(int argc,char**argv){if(argc!=3)return 2;int a=lift_savedata_set_root(argv[1]),b=lift_savedata_set_app_root(argv[2]);printf("roots %d %d\n",a,b);if(a||b)return 3;uint64_t r=call("sceSaveDataInitialize3",0,0);printf("initialize %llu\n",(unsigned long long)r);if(r)return 4;
for(unsigned key=0;key<=5;key++){if(key==4)continue;for(unsigned order=0;order<2;order++){memset(g,0,sizeof g);p32(128,268435457);p32(152,key);p32(156,order);p64(264,1024);p32(272,32);p64(280,4096);p64(288,50000);r=call("sceSaveDataDirNameSearch",128,256);printf("search key=%u order=%u rc=0x%08llx hits=%u returned=%u\n",key,order,(unsigned long long)r,r32(256),r32(276));if(r)return 5;for(unsigned i=0;i<r32(276);i++)printf("slot %u %s\n",i,g+1024+i*32);}}
return 0;}
