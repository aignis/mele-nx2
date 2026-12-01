#define _GNU_SOURCE
#include <sys/mman.h>
#include <sys/wait.h>
#include <ucontext.h>
#include <signal.h>
#include <unistd.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include <assert.h>
#include <setjmp.h>
#include <pthread.h>
#include <sys/syscall.h>
#include <stdarg.h>
#include "lift_savedata.h"
static unsigned stats,opens,reads,closes;static int missing;
static uint8_t g[2*1024*1024];static uint64_t guard=0x5e150200aabbccdd;
static void crash(int sig,siginfo_t*si,void*ctx){ucontext_t*c=ctx;dprintf(2,"NATIVE_STOP signal=%d pc=0x%llx address=%p\n",sig,(unsigned long long)c->uc_mcontext.gregs[REG_RIP],si->si_addr);_exit(42);}
__attribute__((noreturn)) static void unsupported(void){const char*name;__asm__("mov %%r10,%0":"=r"(name));dprintf(2,"NATIVE_STOP missing_import=%s caller=%p\n",name,__builtin_return_address(0));_exit(43);}
static int user_initial(uint32_t*p){assert(p);*p=0x10000001;puts("HLE initial_user=0x10000001 fixture_from_effective_shim=1");return 0;}
static int thread_id(void){return syscall(SYS_gettid);}
static pthread_mutex_t native_mutex=PTHREAD_MUTEX_INITIALIZER;static unsigned locks,unlocks;
static int mutex_lock(void*p){assert(p==(void*)0x2777088);locks++;return pthread_mutex_lock(&native_mutex);}
static int mutex_unlock(void*p){assert(p==(void*)0x2777088);unlocks++;return pthread_mutex_unlock(&native_mutex);}
static size_t wlen16(const uint16_t*p){size_t n=0;while(p[n])n++;return n;}
static uint16_t*wstr16(const uint16_t*a,const uint16_t*b){if(!*b)return (uint16_t*)a;for(;*a;a++){size_t i=0;while(a[i]&&a[i]==b[i])i++;if(!b[i])return (uint16_t*)a;}return NULL;}
static uint16_t*wch16(const uint16_t*a,uint32_t c){for(;;a++){if(*a==(uint16_t)c)return (uint16_t*)a;if(!*a)return NULL;}}
static int wcmp16(const uint16_t*a,const uint16_t*b){while(*a&&*a==*b){a++;b++;}return (int)*a-(int)*b;}
static uint32_t tow16(uint32_t c,uint64_t desc){c&=65535;int up=desc==2;if(up&&((c>='a'&&c<='z')||(c>=0xe0&&c<=0xfe&&c!=0xf7)))return c-32;if(!up&&((c>='A'&&c<='Z')||(c>=0xc0&&c<=0xde&&c!=0xd7)))return c+32;return c;}
static uint16_t*wncpy16(uint16_t*d,const uint16_t*s,size_t n){uint16_t*r=d;for(size_t i=0;i<n;i++){d[i]=*s;if(*s)s++;}return r;}
static uint16_t*wcpy16(uint16_t*d,const uint16_t*s){return wncpy16(d,s,wlen16(s)+1);}
static int wncmp16(const uint16_t*a,const uint16_t*b,size_t n){for(size_t i=0;i<n;i++){if(a[i]!=b[i])return (int)a[i]-(int)b[i];if(!a[i])return 0;}return 0;}
static uint16_t*wrch16(const uint16_t*a,uint32_t c){const uint16_t*r=NULL;for(;;a++){if(*a==(uint16_t)c)r=a;if(!*a)return (uint16_t*)r;}}
static int fmt16(uint16_t*d,size_t cap,const uint16_t*f,va_list args){
 va_list ap;va_copy(ap,args);size_t pos=0;char fmt[256];size_t fl=wlen16(f);assert(fl<256);for(size_t i=0;i<=fl;i++)fmt[i]=(char)f[i];printf("HLE FORMAT fmt=%s\n",fmt);
 for(size_t i=0;f[i];i++){
  if(f[i]!='%'){if(pos+1>=cap){va_end(ap);if(cap)d[cap-1]=0;return -1;}d[pos++]=f[i];continue;}
  i++;if(f[i]=='0'&&f[i+1]=='4'&&f[i+2]=='d'){int v=va_arg(ap,int);char t[32];snprintf(t,sizeof t,"%04d",v);for(int j=0;t[j];j++){assert(pos+1<cap);d[pos++]=t[j];}i+=2;continue;}if(f[i]=='%'){assert(pos+1<cap);d[pos++]='%';continue;}if(f[i]=='l')i++;
  if(f[i]=='s'){const uint16_t*t=va_arg(ap,const uint16_t*);assert(t);while(*t){if(pos+1>=cap){va_end(ap);if(cap)d[cap-1]=0;return -1;}d[pos++]=*t++;}}
  else{dprintf(2,"FORMAT_UNSUPPORTED fmt=%s\n",fmt);_exit(44);}
 }
 assert(pos<cap);d[pos]=0;va_end(ap);return pos;
}
struct Allocation {void*p;size_t size;void*caller;};static struct Allocation allocations[8192];static unsigned allocs,frees,reallocs;
static void record(void*p,size_t n,void*caller){if(!p)return;for(int i=0;i<8192;i++)if(!allocations[i].p){allocations[i]=(struct Allocation){p,n,caller};allocs++;return;}abort();}
static void release(void*p){if(!p)return;for(int i=0;i<8192;i++)if(allocations[i].p==p){allocations[i].p=NULL;frees++;return;}dprintf(2,"UNKNOWN_FREE pointer=%p\n",p);abort();}
static void*gmalloc(size_t n){void*p=malloc(n);record(p,n,__builtin_return_address(0));return p;}
static void*gcalloc(size_t n,size_t z){void*p=calloc(n,z);record(p,n*z,__builtin_return_address(0));return p;}
static void*grelalloc(void*p,size_t n){if(p)release(p);void*r=realloc(p,n);record(r,n,__builtin_return_address(0));reallocs++;return r;}
static void gfree(void*p){release(p);free(p);}
static unsigned output_owned[8192];static unsigned output_count;
static void walk_owned(const void*data,size_t size,int parent){
 for(size_t off=0;off+8<=size;off+=8){void*p;memcpy(&p,(const char*)data+off,8);if(!p)continue;
  for(int i=0;i<8192;i++)if(allocations[i].p==p&&!output_owned[i]){output_owned[i]=1;output_count++;printf("OUTPUT_REACHABILITY allocation=%d bytes=%zu parent=%d offset=%#zx\n",i,allocations[i].size,parent,off);walk_owned(p,allocations[i].size,i);break;}
 }
}
static unsigned live(void){unsigned count=0;for(int i=0;i<8192;i++)if(allocations[i].p){printf("LIVE ptr=%p bytes=%zu caller=%p\n",allocations[i].p,allocations[i].size,allocations[i].caller);count++;}return count;}
static void p32(int p,uint32_t v){memcpy(g+p,&v,4);}static void p64(int p,uint64_t v){memcpy(g+p,&v,8);}
static uint64_t call(const char*n,uint64_t x,uint64_t y,uint64_t z){uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;assert(lift_savedata_hle(n,a,g,sizeof g,&r));return r;}
static int32_t kstat(const char*p,void*out){strcpy((char*)g+1000,p);uint64_t r=call("sceKernelStat",1000,3000,0);memcpy(out,g+3000,120);stats++;printf("READER Stat rc=%#x\n",(unsigned)r);return r;}
static int32_t kopen(const char*p,int flags,int perm){(void)perm;strcpy((char*)g+1000,p);opens++;return call("sceKernelOpen",1000,flags,0);}
static int64_t kread(int fd,void*p,size_t n){assert(n<512000);uint64_t r=call("sceKernelRead",fd,30000,n);if((int64_t)r>=0&&r<=n)memcpy(p,g+30000,r);reads++;return r;}
static int kclose(int fd){closes++;return call("sceKernelClose",fd,0,0);}
static unsigned mounts,umounts;static const char*capture_dir;static const char*expected_dir;
static int32_t kmount(const void*in,void*out){memcpy(g+128,in,64);const char*dir;memcpy(&dir,(char*)in+8,8);assert(strlen(dir)<32);if(capture_dir){assert(!memcmp(dir,capture_dir,strlen(capture_dir)+1));printf("WRITER_MOUNT2 name_bytes_equal=1 dir=%s mode=%u\n",dir,*(const uint32_t*)((const char*)in+24));_exit(0);}if(expected_dir){assert(strlen(dir)==strlen(expected_dir)&&!memcmp(dir,expected_dir,strlen(dir)+1));puts("READER_MOUNT2 name_bytes_equal=1");}strcpy((char*)g+512,dir);p64(136,512);uint64_t r=call("sceSaveDataMount2",128,256,0);if(!r)memcpy(out,g+256,64);mounts++;printf("HLE Mount2 dir=%s mode=%u rc=%#x\n",dir,*(uint32_t*)(g+152),(unsigned)r);return r;}
static int32_t kumount(const char*p){assert(strlen(p)<16);strcpy((char*)g+500,p);uint64_t r=call("sceSaveDataUmount",500,0,0);umounts++;printf("HLE Umount rc=%#x\n",(unsigned)r);return r;}
struct Import {uint64_t slot;const char*name;};
#include "imports.inc"
