
#include "ouncevk_channel_tap.h"
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include <time.h>
#include <stdlib.h>
static unsigned calls,callback_calls,info_calls,writes; static int mode,forbid;
static char output[8192];
uint32_t nvIoctl(uint32_t fd,uint32_t request,void* arg) {
 assert(!forbid);++calls;++callback_calls;assert(fd==42);
 if(request==0xc0104817u){memset(arg,0,16);if(mode==1||mode==3){uint32_t v=31;uint16_t st=0xffff;memcpy((char*)arg+8,&v,4);memcpy((char*)arg+14,&st,2);}return mode==2?7:0;}
 if(request==0x80804816u){++info_calls;for(unsigned i=0;i<32;i++)((uint32_t*)arg)[i]=0xa000+i;return mode==3?9:0;}
 return 123;
}
uint32_t __wrap_nvIoctl(uint32_t,uint32_t,void*);
uint32_t nvIoctl2(uint32_t fd,uint32_t request,void*arg,const void*in,size_t size){(void)fd;(void)request;(void)arg;(void)in;(void)size;return 0;}
const char* lift_session_build(void){return "0123456789abcdef0123456789abcdef";}
const char* lift_session_run(void){return "fedcba9876543210fedcba9876543210";}
int lift_session_fatal_write(const char* p,unsigned long n){assert(n<sizeof output);memcpy(output,p,n);output[n]=0;++writes;return 1;}
int main(int argc,char**argv){assert(argc==2);mode=atoi(argv[1]);unsigned char n[16];LoChannelError e;
 assert(!lo_ouncevk_channel_error(&e));assert(calls==0);
 assert(__wrap_nvIoctl(42,99,n)==123);assert(calls==1);
 lo_ouncevk_channel_range(4096,8192,99,1);
 int fault=mode;mode=0;clock_t a=clock();for(unsigned i=0;i<1000000;i++)assert(__wrap_nvIoctl(42,0xc0104817u,n)==0);clock_t b=clock();
 mode=fault;assert(__wrap_nvIoctl(42,0xc0104817u,n)==(mode==2?7u:0u));
 if(mode==1||mode==2||mode==3){assert(lo_ouncevk_channel_error(&e));assert(info_calls==(mode==2?0u:1u));assert(e.notificationRc==(mode==2?7u:0u));if(mode==1||mode==3)assert(e.info32==31);}
 else assert(!lo_ouncevk_channel_error(&e));
 lo_ouncevk_channel_range(100,200,98,1);lo_ouncevk_channel_range(4096,8192,99,1);lo_ouncevk_channel_range(0,0,98,0);forbid=1;lo_ouncevk_channel_dump();lo_ouncevk_channel_dump();assert(writes==1);assert(strstr(output,"address_available=0"));assert(strstr(output,"host_begin=4096 bytes=8192 vk_buffer=99"));assert(calls==callback_calls);if(mode==3)assert(strstr(output,"raw_rc=9 raw_valid=0"));if(mode==2)assert(strstr(output,"class_available=0"));
 printf("PASS mode=%d calls=%u info_calls=%u ns_per_health=%.2f\n%s",fault,calls,info_calls,1e9*(double)(b-a)/CLOCKS_PER_SEC/1000000,output);return 0;
}
