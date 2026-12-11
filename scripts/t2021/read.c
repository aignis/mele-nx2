#define _GNU_SOURCE
#include <sys/uio.h>
#include <stdlib.h>
#include <stdio.h>
#include <stdint.h>
#include <unistd.h>
int main(int argc,char **argv){if(argc<3)return 2;for(int i=2;i<argc;i++){unsigned long long a;unsigned n;if(sscanf(argv[i],"%llx:%u",&a,&n)!=2||n>4096)return 2;unsigned char b[4096];struct iovec l={b,n},r={(void*)(uintptr_t)a,n};if(process_vm_readv(atoi(argv[1]),&l,1,&r,1,0)!=n){perror("read");return 3;}printf("%llx ",a);for(unsigned j=0;j<n;j++)printf("%02x",b[j]);puts("");}return 0;}
