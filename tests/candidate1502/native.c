#define _GNU_SOURCE
#include <sys/mman.h>
#include <ucontext.h>
#include <signal.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include <assert.h>
#include "lift_savedata.h"
static uint8_t g[2*1024*1024];static uint64_t guard=0x5e150200aabbccdd;
static void crash(int sig,siginfo_t*si,void*ctx){ucontext_t*c=ctx;dprintf(2,"NATIVE_STOP signal=%d pc=0x%llx address=%p\n",sig,(unsigned long long)c->uc_mcontext.gregs[REG_RIP],si->si_addr);_exit(42);}
__attribute__((noreturn)) static void unsupported(void){const char*name;__asm__("mov %%r10,%0":"=r"(name));dprintf(2,"NATIVE_STOP missing_import=%s caller=%p\n",name,__builtin_return_address(0));_exit(43);}
static size_t wlen16(const uint16_t*p){size_t n=0;while(p[n])n++;return n;}
static void p32(int p,uint32_t v){memcpy(g+p,&v,4);}static void p64(int p,uint64_t v){memcpy(g+p,&v,8);}
static uint64_t call(const char*n,uint64_t x,uint64_t y,uint64_t z){uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;assert(lift_savedata_hle(n,a,g,sizeof g,&r));return r;}
struct Import {uint64_t slot;const char*name;};
#include "imports.inc"
int main(int argc,char**argv){assert(argc==3||argc==4);setbuf(stdout,NULL);struct sigaction act={0};act.sa_sigaction=crash;act.sa_flags=SA_SIGINFO;sigaction(SIGSEGV,&act,0);sigaction(SIGILL,&act,0);sigaction(SIGBUS,&act,0);sigaction(SIGALRM,&act,0);alarm(15);
 assert(!lift_savedata_set_root(argv[2]));assert(!call("sceSaveDataInitialize3",0,0,0));p32(1200,268435457);p32(1224,3);p32(1228,1);p64(1308,8192);p32(1316,1024);p64(1324,65536);p64(1332,1500000);assert(!call("sceSaveDataDirNameSearch",1200,1300,0)&&!strcmp((char*)g+8192,"M1.GamerProfile"));
 strcpy((char*)g+512,"M1.GamerProfile");p32(128,268435457);p64(136,512);p64(144,161);p32(152,1);assert(!call("sceSaveDataMount2",128,256,0));strcpy((char*)g+1000,"/savedata0/GamerProfile.ps4sav");
 {uint64_t a[38]={0},r=0xfeedface;a[5]=1000;a[4]=3000;memset(g+3000,0xa5,256);assert(!lift_savedata_hle("sceKernelStat",a,g,sizeof g,&r)&&r==0xfeedface);for(int i=0;i<256;i++)assert(g[3000+i]==0xa5);puts("STAT_PROBE provider_handled=0 result_untouched=1 output_untouched=1 mounted=RO");}
 uint64_t fd=call("sceKernelOpen",1000,0,0);assert(fd==0x145800);assert(call("sceKernelRead",fd,30000,512000)==2250);assert(!call("sceKernelClose",fd,0,0));assert(!call("sceSaveDataUmount",256,0,0));
 FILE*f=fopen(argv[1],"rb");assert(f&&!fseek(f,0,SEEK_END));size_t size=ftell(f);assert(!fseek(f,65536,SEEK_SET));void*image=mmap((void*)65536,0x3000000-65536,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);assert(image==(void*)65536);assert(fread(image,1,size-65536,f)==size-65536);fclose(f);
 /* Standard ABI bindings only. Guest code and serialized bytes are unmodified. */
 uint8_t*thunks=mmap(NULL,65536,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(thunks!=MAP_FAILED);
 for(size_t i=0;i<sizeof(imports)/sizeof(imports[0]);i++){
  const char*n=imports[i].name;void*fn=NULL;
  if(!strcmp(n,"malloc")||!strcmp(n,"free")||!strcmp(n,"realloc")||!strcmp(n,"calloc")||!strcmp(n,"memcpy")||!strcmp(n,"memmove")||!strcmp(n,"memset")||!strcmp(n,"memcmp")||!strcmp(n,"strlen")||!strcmp(n,"strcmp")||!strcmp(n,"strncmp"))fn=dlsym(RTLD_DEFAULT,n);
  if(!strcmp(n,"wcslen"))fn=wlen16;
  if(!fn){uint8_t*t=thunks+32*i;t[0]=0x49;t[1]=0xba;uint64_t name=(uintptr_t)n;memcpy(t+2,&name,8);t[10]=0x49;t[11]=0xbb;uint64_t dest=(uintptr_t)unsupported;memcpy(t+12,&dest,8);t[20]=0x41;t[21]=0xff;t[22]=0xe3;fn=t;}
  memcpy((void*)imports[i].slot,&fn,8);
 }
 *(uint64_t*)0x259ab00=(uintptr_t)&guard;
 assert(!mprotect((void*)65536,0x1d00000-65536,PROT_READ|PROT_EXEC));
 struct {void*data;int32_t count,capacity;} bytes={g+30000,2250,2250};
 const char*mode=argc==4?argv[3]:"real";
 if(!strcmp(mode,"corrupt"))g[30017]^=0x40;
 if(!strcmp(mode,"truncated"))bytes.count=11;
 uint8_t*profile=calloc(1,4096);assert(profile);profile[0x53c]=2; /* Caller 0x1c5953f-0x1c5956c sets profile bit after name match. */
 printf("NATIVE_ENTER function=0x1c4ac50 input=real_provider_read bytes=%d object_bytes=4096 flag53c=%u\n",bytes.count,profile[0x53c]);
 uint64_t(*consume)(void*,void*)=(void*)0x1c4ac50;uint64_t result=consume(&bytes,profile);
 uint32_t version;memcpy(&version,profile+0x524,4);printf("NATIVE_RETURN result=0x%llx flag53c=%u version=%u\n",(unsigned long long)result,profile[0x53c],version);
 uint32_t count;memcpy(&count,profile+0x258,4);void*items;memcpy(&items,profile+0x250,8);
 if(!strcmp(mode,"real")){
  assert(result==1&&(profile[0x53c]&3)==3&&version==50&&count==98&&items);
  assert(!memcmp(items,g+30008,98*8));
  printf("DECODED pairs_at_250=%u first_id=%u pairs_equal_serialized_input=1\n",count,*(uint32_t*)items);
 }else{assert(!result&&!(profile[0x53c]&1));printf("NEGATIVE mode=%s rejected=1\n",mode);}
 return 0;
}
