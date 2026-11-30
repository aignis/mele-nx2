#include <assert.h>
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
int64_t host_sh_call(uint64_t,uint64_t*);
static int64_t sh_call(uint64_t op,uint64_t *b){return host_sh_call(op,b);}
#define ME1_HOST_ROOT "/data/local/tmp/me1-bank/game/"
#include "resolver.h"
int main(void){
 const char *paths[]={"/app0/BIOGame/CookedOrbis/Coalesced_INT.bin","/app0/biogame/cookedorbis/coalesced_int.BIN"};
 for(unsigned i=0;i<2;i++){
  errno=0;int64_t fd=sh_open(paths[i]);int err=errno;
  printf("OPEN path=%s fd=%"PRId64" errno=%d\n",paths[i],fd,err);if(fd<0)return 1;
  int64_t size=sh_flen(fd);uint8_t buf[4096];uint64_t total=0,hash=UINT64_C(14695981039346656037);
  while(total<(uint64_t)size){uint64_t want=(uint64_t)size-total;if(want>sizeof buf)want=sizeof buf;errno=0;uint64_t n=sh_read(fd,buf,want);if(!n){printf("READ_FAIL offset=%"PRIu64" errno=%d\n",total,errno);return 2;}for(uint64_t j=0;j<n;j++){hash^=buf[j];hash*=UINT64_C(1099511628211);}total+=n;}
  sh_close(fd);printf("READ bytes=%"PRIu64" size=%"PRId64" fnv64=%016"PRIx64"\n",total,size,hash);assert(total>0&&total==(uint64_t)size);
 }
 const char *bad[]={"/app0/BioGame/CookedOrbis/t1178-does-not-exist.bin","/app0/BioGame/CookedOrbis/Coalesced_INT.bin/child"};
 for(unsigned i=0;i<2;i++){errno=0;int64_t fd=sh_open(bad[i]);int err=errno;printf("NEGATIVE path=%s fd=%"PRId64" errno=%d text=%s\n",bad[i],fd,err,strerror(err));assert(fd<0);assert(err==(i?ENOTDIR:ENOENT));}
 puts("PASS actual adapter open/read and explicit negative errors");return 0;
}
