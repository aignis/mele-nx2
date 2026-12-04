#define _GNU_SOURCE
#include <sys/uio.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <unistd.h>
#include <signal.h>
static void readmem(int pid,uintptr_t a,void *b,size_t n){struct iovec l={b,n},r={(void*)a,n};if(process_vm_readv(pid,&l,1,&r,1,0)!=(ssize_t)n){perror("read");exit(3);}}
int main(int argc,char **v){if(argc!=7)return 2;int pid=atoi(v[1]);unsigned enabled,active,count;uintptr_t en=strtoull(v[2],0,16),ac=strtoull(v[3],0,16),co=strtoull(v[4],0,16),ts=strtoull(v[5],0,16);readmem(pid,en,&enabled,4);if(enabled)return 4;for(unsigned i=0;;i++){readmem(pid,ac,&active,4);if(!active)break;if(i>10000)return 5;usleep(1000);}readmem(pid,co,&count,4);if(count>128)return 6;size_t n=count*(16+512*48);void*b=malloc(n?n:1);readmem(pid,ts,b,n);FILE*f=fopen(v[6],"wb");if(!f)return 7;fwrite(b,1,n,f);fclose(f);printf("threads=%u bytes=%zu\n",count,n);}
