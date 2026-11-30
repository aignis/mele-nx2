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
  i++;if(f[i]=='%'){assert(pos+1<cap);d[pos++]='%';continue;}if(f[i]=='l')i++;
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
static unsigned mounts,umounts;
static int32_t kmount(const void*in,void*out){memcpy(g+128,in,64);const char*dir;memcpy(&dir,(char*)in+8,8);assert(strlen(dir)<32);strcpy((char*)g+512,dir);p64(136,512);uint64_t r=call("sceSaveDataMount2",128,256,0);if(!r)memcpy(out,g+256,64);mounts++;printf("HLE Mount2 dir=%s mode=%u rc=%#x\n",dir,*(uint32_t*)(g+152),(unsigned)r);return r;}
static int32_t kumount(const char*p){assert(strlen(p)<16);strcpy((char*)g+500,p);uint64_t r=call("sceSaveDataUmount",500,0,0);umounts++;printf("HLE Umount rc=%#x\n",(unsigned)r);return r;}
struct Import {uint64_t slot;const char*name;};
#include "imports.inc"
int main(int argc,char**argv){assert(argc==3||argc==4);setbuf(stdout,NULL);struct sigaction act={0};act.sa_sigaction=crash;act.sa_flags=SA_SIGINFO;sigaction(SIGSEGV,&act,0);sigaction(SIGILL,&act,0);sigaction(SIGBUS,&act,0);sigaction(SIGALRM,&act,0);alarm(45);
 assert(!lift_savedata_set_root(argv[2]));assert(!call("sceSaveDataInitialize3",0,0,0));p32(1200,268435457);p32(1224,3);p32(1228,1);p64(1308,8192);p32(1316,1024);p64(1324,65536);p64(1332,1500000);assert(!call("sceSaveDataDirNameSearch",1200,1300,0)&&!strcmp((char*)g+8192,"M1.GamerProfile"));
 const char*mode=argc==4?argv[3]:"real";missing=!strcmp(mode,"absent");
 FILE*f=fopen(argv[1],"rb");assert(f&&!fseek(f,0,SEEK_END));size_t size=ftell(f);assert(!fseek(f,65536,SEEK_SET));void*image=mmap((void*)65536,0x3000000-65536,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS|MAP_FIXED_NOREPLACE,-1,0);assert(image==(void*)65536);assert(fread(image,1,size-65536,f)==size-65536);fclose(f);
 /* Standard ABI bindings only. Guest code and serialized bytes are unmodified. */
 uint8_t*thunks=mmap(NULL,65536,PROT_READ|PROT_WRITE|PROT_EXEC,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(thunks!=MAP_FAILED);
 for(size_t i=0;i<sizeof(imports)/sizeof(imports[0]);i++){
  const char*n=imports[i].name;void*fn=NULL;
  if(!strcmp(n,"malloc")||!strcmp(n,"free")||!strcmp(n,"realloc")||!strcmp(n,"calloc")||!strcmp(n,"memcpy")||!strcmp(n,"memmove")||!strcmp(n,"memset")||!strcmp(n,"memcmp")||!strcmp(n,"strlen")||!strcmp(n,"strcmp")||!strcmp(n,"strncmp")||!strcmp(n,"strcpy")||!strcmp(n,"strncpy")||!strcmp(n,"strcat")||!strcmp(n,"strchr")||!strcmp(n,"strrchr"))fn=dlsym(RTLD_DEFAULT,n);
  if(!strcmp(n,"malloc"))fn=gmalloc;if(!strcmp(n,"calloc"))fn=gcalloc;if(!strcmp(n,"realloc"))fn=grelalloc;if(!strcmp(n,"free"))fn=gfree;
  if(!strcmp(n,"wcslen"))fn=wlen16;if(!strcmp(n,"wcsstr"))fn=wstr16;if(!strcmp(n,"wcschr"))fn=wch16;if(!strcmp(n,"wcscmp"))fn=wcmp16;if(!strcmp(n,"_Towctrans"))fn=tow16;
  if(!strcmp(n,"sceUserServiceGetInitialUser"))fn=user_initial;
  if(!strcmp(n,"scePthreadGetthreadid"))fn=thread_id;
  if(!strcmp(n,"scePthreadMutexLock"))fn=mutex_lock;
  if(!strcmp(n,"scePthreadMutexUnlock"))fn=mutex_unlock;
  if(!strcmp(n,"vsnwprintf_s"))fn=fmt16;
  if(!strcmp(n,"wcsncpy"))fn=wncpy16;if(!strcmp(n,"wcscpy"))fn=wcpy16;if(!strcmp(n,"wcsncmp"))fn=wncmp16;if(!strcmp(n,"wcsrchr"))fn=wrch16;
  if(!strcmp(n,"sceSaveDataMount2"))fn=kmount;if(!strcmp(n,"sceSaveDataUmount"))fn=kumount;
  if(!strcmp(n,"sceKernelStat"))fn=kstat;
  if(!strcmp(n,"sceKernelOpen"))fn=kopen;
  if(!strcmp(n,"sceKernelRead"))fn=kread;
  if(!strcmp(n,"sceKernelClose"))fn=kclose;
  if(!fn){uint8_t*t=thunks+32*i;t[0]=0x49;t[1]=0xba;uint64_t name=(uintptr_t)n;memcpy(t+2,&name,8);t[10]=0x49;t[11]=0xbb;uint64_t dest=(uintptr_t)unsupported;memcpy(t+12,&dest,8);t[20]=0x41;t[21]=0xff;t[22]=0xe3;fn=t;}
  memcpy((void*)imports[i].slot,&fn,8);
 }
 *(uint64_t*)0x259ab00=(uintptr_t)&guard;
 assert(!mprotect((void*)65536,0x1d00000-65536,PROT_READ|PROT_EXEC));
 struct {void*data;int32_t count,capacity;} bytes={0};
 uint16_t name[128]={0};const char*ascii="GamerProfile.ps4sav";for(int i=0;ascii[i];i++)name[i]=ascii[i];
 puts("FULL_READER enter=0x161fdd0 empty_TArray=1");
 void(*reader)(void*,void*,void*)=(void*)0x161fdd0;reader(NULL,&bytes,name);printf("READER_RESOURCE locks=%u unlocks=%u recursion=%u live=%u\n",locks,unlocks,*(unsigned*)0x2777094,live());
 printf("FULL_READER returned=1 stat=%u open=%u read=%u close=%u bytes=%d capacity=%d\n",stats,opens,reads,closes,bytes.count,bytes.capacity);
 assert(locks==1&&unlocks==1&&*(uint32_t*)0x2777094==0&&mounts==1&&umounts==1);
 void*allocator=*(void**)0x267e520;assert(allocator);
 unsigned owned=0;for(int i=0;i<8192;i++)if(allocations[i].p){assert(allocations[i].p==allocator||allocations[i].p==bytes.data);owned++;}
 assert(owned==(missing?1u:2u));assert(allocs-frees==owned);printf("READER_ALLOC allocs=%u frees=%u temporaries_retained=0 caller_buffer=%u singleton=1\n",allocs,frees,!missing);
 strcpy((char*)g+1000,"/savedata0/GamerProfile.ps4sav");assert(call("sceKernelStat",1000,3000,0)==0x80020002);puts("MOUNT_RELEASE verified_unmounted=1");
 if(missing){assert(stats==1&&!opens&&!reads&&!closes&&!bytes.count&&!bytes.data);puts("ABSENT cleanup_returned=1 temporary_allocations=0");}
 if(!missing){assert(stats==1&&opens==1&&reads==1&&closes==1);assert(!memcmp(bytes.data,g+30000,bytes.count));puts("INPUT_MATCHES_PROVIDER_READ exact_bytes=1");}
 uint8_t*profile=calloc(1,4096);assert(profile);profile[0x53c]=2; /* Caller 0x1c5953f-0x1c5956c sets profile bit after name match. */
 printf("NATIVE_ENTER function=0x1c4ac50 input=real_provider_read bytes=%d object_bytes=4096 flag53c=%u\n",bytes.count,profile[0x53c]);
 uint64_t(*consume)(void*,void*)=(void*)0x1c4ac50;uint64_t result=consume(&bytes,profile);
 uint32_t version;memcpy(&version,profile+0x524,4);printf("NATIVE_RETURN result=0x%llx flag53c=%u version=%u\n",(unsigned long long)result,profile[0x53c],version);
 uint32_t count;memcpy(&count,profile+0x258,4);void*items;memcpy(&items,profile+0x250,8);
 if(!strcmp(mode,"real")){
  assert(result==1&&(profile[0x53c]&3)==3&&version==50&&count==98&&items);
  assert(!memcmp(items,(char*)bytes.data+8,98*8));
  printf("DECODED pairs_at_250=%u first_id=%u pairs_equal_serialized_input=1\n",count,*(uint32_t*)items);
 }else{assert(!result&&!(profile[0x53c]&1));printf("NEGATIVE mode=%s rejected=1\n",mode);}
 printf("CONSUMER_RESOURCE live=%u allocs=%u frees=%u reallocs=%u\n",live(),allocs,frees,reallocs);
 /* Caller-owned input and output buffers: release via original allocator method.
  * This is bank teardown, not a UBioGamerProfile destructor or installation. */
 void(*guest_free)(void*,void*)=(void*)0x164a2e0;
 guest_free(allocator,bytes.data);bytes.data=NULL;bytes.count=bytes.capacity=0;
 walk_owned(profile,4096,-1);
 for(int i=0;i<8192;i++)if(allocations[i].p&&allocations[i].p!=allocator)assert(output_owned[i]);
 printf("OUTPUT_GRAPH all_retained_allocations_reachable=1 allocations=%u\n",output_count);
 for(int i=0;i<8192;i++)if(output_owned[i])guest_free(allocator,allocations[i].p);
 free(profile);
 assert(live()==1);printf("TEARDOWN bank_released_reachable_graph=1 original_profile_destructor=0 singleton_retained=1 allocs=%u frees=%u\n",allocs,frees);
 return 0;
}
