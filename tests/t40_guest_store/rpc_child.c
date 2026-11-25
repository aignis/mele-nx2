#define _GNU_SOURCE
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <unistd.h>
#include <sys/mman.h>
#include <string.h>
#include <errno.h>
#include "lift_guest_arena.h"
uint8_t *guest;static int channel;
typedef struct {uint64_t op,address,size,token;} Message;
static void all(int fd,void*buf,size_t n,int sending){for(size_t off=0;off<n;){ssize_t k=sending?write(fd,(char*)buf+off,n-off):read(fd,(char*)buf+off,n-off);if(k<0&&errno==EINTR)continue;if(k<=0)_exit(61);off+=(size_t)k;}}
static uint64_t rpc(uint64_t op,uint64_t address,uint64_t size,uint64_t token){Message m={op,address,size,token};all(channel,&m,sizeof(m),1);all(channel,&m,sizeof(m),0);return m.token;}
uint64_t lift_vc_memory_write_acquire(uint64_t address,uint64_t size){return rpc(1,address,size,0);}
void lift_vc_memory_write_release(uint64_t token){(void)rpc(2,0,0,token);}
extern void generated_110912(void*,uint64_t,const void*),raw_110912(void*,uint64_t,const void*);
int main(int argc,char**argv){if(argc!=9)return 60;channel=atoi(argv[1]);int backing=atoi(argv[2]);uint64_t offset=strtoull(argv[3],0,0),begin=strtoull(argv[4],0,0),disp=strtoull(argv[5],0,0);int raw=atoi(argv[6]),aliases=atoi(argv[7]);size_t size=strtoull(argv[8],0,0);
 unsigned char data[16];for(unsigned i=0;i<16;i++)data[i]=0xa0+i;
 void *views[2];for(unsigned i=0;i<2;i++){views[i]=mmap(0,size,PROT_READ|PROT_WRITE,MAP_SHARED,backing,(off_t)offset);if(views[i]==MAP_FAILED)return 62;}
 for(int i=0;i<(aliases?2:1);i++){
  guest=(uint8_t*)((uintptr_t)views[i]-begin);
  if(raw)(void)rpc(0,begin+disp,16,0);
  if(raw)raw_110912(guest,begin+disp-0x54,data);else generated_110912(guest,begin+disp-0x54,data);
  if(memcmp((unsigned char*)views[1-i]+disp,data,16))return 63;
  fprintf(stderr,"T40_ARM_STORE guest_pc=0x110912 host_alias=%p canonical=0x%llx bytes=16 reserved=%d\n",views[i],(unsigned long long)(begin+disp),!raw);
 }
 (void)rpc(3,0,0,0);return 0;}
