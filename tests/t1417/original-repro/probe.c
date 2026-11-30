#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <signal.h>
#include <ucontext.h>
#include <sys/mman.h>
#include <unistd.h>
static void ill(int sig,siginfo_t* info,void* v) {
 ucontext_t* c=v;char b[128];int n=snprintf(b,sizeof b,"SIGILL pc=0x%llx\n",(unsigned long long)c->uc_mcontext.pc);write(1,b,n);_exit(42);
}
int main(int argc,char** argv){
 if(argc!=3)return 90;
 void* m=mmap((void*)0xacaa000,4096,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED,-1,0);if(m==MAP_FAILED)return 91;
 FILE* f=fopen(argv[1],"rb");if(!f)return 92;if(fread((char*)m+0x940,1,0x614,f)!=0x614)return 93;fclose(f);
 mprotect(m,4096,PROT_READ|PROT_EXEC);__builtin___clear_cache(m,(char*)m+4096);
 struct sigaction s={0};s.sa_sigaction=ill;s.sa_flags=SA_SIGINFO;sigaction(SIGILL,&s,0);
 unsigned char context[1024]={0};unsigned char regx[]={0x90,0x2e},bregx[]={0x92,0x2e,0},literal[]={0x30};
 unsigned char* e=atoi(argv[2])==1?regx:atoi(argv[2])==2?bregx:literal;size_t n=atoi(argv[2])==1?2:atoi(argv[2])==2?3:1;
 uint64_t (*fn)(void*,void*,void*,uint64_t)=(void*)0xacaa940;
 uint64_t r=fn(e,e+n,context,0);printf("RETURN %llu\n",(unsigned long long)r);return r!=0;
}
