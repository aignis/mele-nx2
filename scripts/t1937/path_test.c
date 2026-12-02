#define _GNU_SOURCE
#define ME1_HOST_BENCH
#include "platform.c"
#include <stdlib.h>
#include <assert.h>
static void put(const char *p){int fd=open(p,O_WRONLY|O_CREAT,0600);assert(fd>=0);assert(write(fd,"payload",7)==7);close(fd);}
int main(void){
 char tmp[]="/tmp/t1937-path-XXXXXX";assert(mkdtemp(tmp));assert(chdir(tmp)==0);assert(mkdir("BioGame",0700)==0);put("BioGame/Coalesced_INT.bin");
 char exact[4096],fold[4096],missing[4096];snprintf(exact,sizeof exact,"%s/BioGame/Coalesced_INT.bin",tmp);snprintf(fold,sizeof fold,"%s/BIOGame/coalesced_int.BIN",tmp);snprintf(missing,sizeof missing,"%s/BIOGame/missing",tmp);
 int a=open_casefold(exact),b=open_casefold(fold);assert(a>=0&&b>=0);char x[8]={0},y[8]={0};assert(read(a,x,7)==7&&read(b,y,7)==7&&!strcmp(x,y));close(a);close(b);assert(open_casefold(missing)<0);
 put("BioGame/COALESCED_INT.BIN");assert(open_casefold(fold)<0&&errno==EEXIST);a=open_casefold(exact);assert(a>=0);close(a);
 puts("PASS exact/folded bytes, missing failure, ambiguous failure, exact wins");return 0;
}
