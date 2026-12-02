#define _GNU_SOURCE
#include <sys/uio.h>
#include <time.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <unistd.h>
#include <errno.h>
#include <string.h>
/* Diagnostic window only, after stationary timing windows. Never attach/stop target. */
static unsigned long long ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (unsigned long long)t.tv_sec*1000000000+t.tv_nsec;}
static void readproc(int pid,int tid,const char *name){char path[160],b[1024];snprintf(path,sizeof path,"/proc/%d/task/%d/%s",pid,tid,name);FILE*f=fopen(path,"r");if(!f){printf("ERR:%d",errno);return;}size_t n=fread(b,1,sizeof b-1,f);fclose(f);for(size_t i=0;i<n;i++)if(b[i]=='\n'||b[i]=='\t'||b[i]=='\r')b[i]=' ';b[n]=0;fputs(b,stdout);}
int main(int argc,char**argv){static unsigned long long fixture=123;int self=argc==2&&!strcmp(argv[1],"--self-test");if(!self&&argc!=5)return 2;int pid=self?getpid():atoi(argv[1]),draw=self?pid:atoi(argv[2]);unsigned long long addr=self?(unsigned long long)(uintptr_t)&fixture:strtoull(argv[3],0,0);int seconds=self?1:atoi(argv[4]);if(pid<1||draw<1||seconds<1||seconds>30)return 2;unsigned long long end=ns()+(unsigned long long)seconds*1000000000;puts("begin_ns\tflip_before\ttid\tsyscall\twchan\tstat\tflip_after\tend_ns");
while(ns()<end){for(int i=0;i<2;i++){int tid=i?draw:pid;unsigned long long begin=ns(),a=0,b=0;struct iovec l={&a,8},r={(void*)(uintptr_t)addr,8};if(process_vm_readv(pid,&l,1,&r,1,0)!=8){perror("flip read");return 3;}printf("%llu\t%llu\t%d\t",begin,a,tid);readproc(pid,tid,"syscall");putchar('\t');readproc(pid,tid,"wchan");putchar('\t');readproc(pid,tid,"stat");l.iov_base=&b;if(process_vm_readv(pid,&l,1,&r,1,0)!=8)return 3;printf("\t%llu\t%llu\n",b,ns());}struct timespec delay={0,10000000};nanosleep(&delay,0);}return fflush(stdout)?4:0;}
