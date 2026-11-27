
#include "ouncevk_channel_tap.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
uint32_t __wrap_nvIoctl(uint32_t,uint32_t,void*);
uint32_t __wrap_nvIoctl2(uint32_t,uint32_t,void*,const void*,size_t);
static int mode,forbid,reentered,inside;static unsigned health,raw,other,submits,writes;static char logtext[8192];
uint32_t nvIoctl(uint32_t fd,uint32_t request,void* arg){
 assert(!forbid);assert(fd==42);
 if(request==0xc0104817u){++health;memset(arg,0,16);if(mode!=4){uint32_t v=31;uint16_t st=0xffff;memcpy((char*)arg+8,&v,4);memcpy((char*)arg+14,&st,2);}return mode==2?7:0;}
 if(request==0x80804816u){++raw;if(mode==5 && !inside){inside=1;unsigned char n[16];assert(__wrap_nvIoctl(42,0xc0104817u,n)==0);lo_ouncevk_channel_dump();inside=0;reentered=1;}for(unsigned i=0;i<32;i++)((uint32_t*)arg)[i]=0xb000+i;return mode==3?9:0;}
 ++other;return 123;
}
uint32_t nvIoctl2(uint32_t fd,uint32_t request,void* arg,const void* in,size_t size){assert(!forbid && fd==42 && size==8 && arg && in);++submits;return request==0xc018481bu?44:45;}
const char* lift_session_build(void){return "0123456789abcdef0123456789abcdef";}
const char* lift_session_run(void){return "fedcba9876543210fedcba9876543210";}
int lift_session_fatal_write(const char* p,unsigned long n){assert(n<sizeof logtext);memcpy(logtext,p,n);logtext[n]=0;++writes;if(mode==6)lo_ouncevk_channel_dump();return 1;}
int main(int argc,char**argv){assert(argc==2);mode=atoi(argv[1]);unsigned char n[16]={0};LoChannelError e;
 lo_ouncevk_channel_range(4096,8192,99,1);assert(!lo_ouncevk_channel_error(&e));assert(health==0);
 assert(__wrap_nvIoctl(42,99,n)==123 && other==1);
 assert(__wrap_nvIoctl2(42,99,n,n,8)==45 && health==0);
 if(mode==0)assert(__wrap_nvIoctl(42,0xc0104817u,n)==0);
 else assert(__wrap_nvIoctl2(42,0xc018481bu,n,n,8)==44);
 assert(lo_ouncevk_channel_error(&e));assert(health==(mode==5?2u:1u));assert(raw==(mode==2?0u:1u));
 /* Already persisted at the ioctl boundary, before any fatal reader. */
 assert(writes==1);if(mode==5)assert(reentered);
 unsigned h=health,r=raw;assert(__wrap_nvIoctl2(42,0xc018481bu,n,n,8)==44);assert(health==h && raw==r);
 forbid=1;lo_ouncevk_channel_dump();assert(lo_ouncevk_channel_error(&e));assert(writes==1);assert(strstr(logtext,"address_available=0"));assert(strstr(logtext,"host_begin=4096 bytes=8192 vk_buffer=99"));
 if(mode==0)assert(strstr(logtext,"trigger_source=1 trigger_rc=0"));else assert(strstr(logtext,"trigger_source=2 trigger_rc=44"));
 if(mode==2||mode==4)assert(strstr(logtext,"class_available=0"));else assert(strstr(logtext,"class_available=1"));
 if(mode==3)assert(strstr(logtext,"raw_rc=9 raw_valid=0"));
 printf("PASS mode=%d health=%u raw=%u reentry=%d writes=%u\n%s",mode,health,raw,reentered,writes,logtext);return 0;
}
