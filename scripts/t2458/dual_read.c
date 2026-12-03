#define _GNU_SOURCE
#include <sys/uio.h>
#include <unistd.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <errno.h>
#include <string.h>
int main(int argc,char**argv){
 if(argc<4)return 2;int pid=atoi(argv[1]);unsigned long long addr=strtoull(argv[2],0,16);size_t n=strtoul(argv[3],0,0);if(!n||n>4096)return 2;
 unsigned char a[4096]={0},b[4096]={0};struct iovec local={a,n},remote={(void*)(uintptr_t)addr,n};errno=0;
 ssize_t nr=process_vm_readv(pid,&local,1,&remote,1,0);int e1=errno;char path[80];snprintf(path,sizeof path,"/proc/%d/mem",pid);errno=0;int fd=open(path,O_RDONLY);ssize_t mr=fd<0?-1:pread(fd,b,n,(off_t)addr);int e2=errno;if(fd>=0)close(fd);
 printf("{\"address\":%llu,\"size\":%zu,\"pvm_rc\":%zd,\"pvm_errno\":%d,\"mem_rc\":%zd,\"mem_errno\":%d,\"pvm_hex\":\"",addr,n,nr,e1,mr,e2);
 for(ssize_t i=0;i<nr;i++)printf("%02x",a[i]);printf("\",\"mem_hex\":\"");for(ssize_t i=0;i<mr;i++)printf("%02x",b[i]);printf("\",\"equal\":%s}\n",nr==(ssize_t)n&&mr==(ssize_t)n&&!memcmp(a,b,n)?"true":"false");return 0;
}
