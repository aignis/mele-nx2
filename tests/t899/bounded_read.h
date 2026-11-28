/* Harness only. Same guest+offset addressing as the GNM consumer. */
#ifndef T899_BOUNDED_READ_H
#define T899_BOUNDED_READ_H
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#define T899_MAX_READ (1024u*1024u)
enum { T899_OK=1,T899_RANGE=-1,T899_UNREADABLE=-2,T899_LIMIT=-3,T899_NOMEM=-4,T899_UNSTABLE=-5 };
static int t899_readable(uintptr_t start,size_t n){
 if(!n)return 1;
 if(n>UINTPTR_MAX-start)return 0;
 uintptr_t cursor=start,end=start+n;
 FILE *f=fopen("/proc/self/maps","r");if(!f)return 0;
 char line[1024],perms[5];unsigned long long lo,hi;
 while(fgets(line,sizeof line,f)){
  if(sscanf(line,"%llx-%llx %4s",&lo,&hi,perms)!=3)continue;
  if(hi<=cursor)continue;
  if(lo>cursor||perms[0]!='r')break;
  cursor=(uintptr_t)hi;
  if(cursor>=end){fclose(f);return 1;}
 }
 fclose(f);return 0;
}
static int t899_read(const uint8_t *base,uint64_t arena,uint64_t offset,void *out,size_t n){
 if(n>T899_MAX_READ)return T899_LIMIT;
 if(!n)return T899_OK; /* Explicit empty API range, no memory read. */
 if(!base||!offset||offset>=arena||n>arena-offset||
    offset>UINTPTR_MAX-(uintptr_t)base)return T899_RANGE;
 uintptr_t start=(uintptr_t)base+(uintptr_t)offset;
 if(!t899_readable(start,n))return T899_UNREADABLE;
 memcpy(out,(const void*)start,n);return T899_OK;
}
static int t899_stable(const uint8_t *base,uint64_t arena,uint64_t offset,
                        void *out,size_t n,void (*between)(void*),void *context){
 if(n>T899_MAX_READ)return T899_LIMIT;
 if(!n)return T899_OK;
 void *again=malloc(n);if(!again)return T899_NOMEM;
 int rc=t899_read(base,arena,offset,out,n);
 if(rc==T899_OK){
  if(between)between(context);
  rc=t899_read(base,arena,offset,again,n);
  if(rc==T899_OK&&memcmp(out,again,n))rc=T899_UNSTABLE;
 }
 free(again);return rc;
}
typedef struct {uint64_t address[2][16];uint32_t size[2][16];} T899Arrays;
static int t899_arrays(const uint8_t *base,uint64_t arena,uint64_t count,
 uint64_t da,uint64_t ds,uint64_t ca,uint64_t cs,T899Arrays *out){
 if(!count||count>16)return T899_LIMIT;
 if((ca==0)!=(cs==0))return T899_RANGE;
 int rc=t899_stable(base,arena,da,out->address[0],count*8,0,0);
 if(rc!=T899_OK)return rc;
 rc=t899_stable(base,arena,ds,out->size[0],count*4,0,0);
 if(rc!=T899_OK)return rc;
 if(!ca){memset(out->address[1],0,sizeof out->address[1]);memset(out->size[1],0,sizeof out->size[1]);return T899_OK;}
 rc=t899_stable(base,arena,ca,out->address[1],count*8,0,0);
 if(rc!=T899_OK)return rc;
 return t899_stable(base,arena,cs,out->size[1],count*4,0,0);
}
#endif
