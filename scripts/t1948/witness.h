#include <sys/mman.h>
#include <sys/uio.h>
#include <fcntl.h>
#include <errno.h>
#include "decode.h"
static volatile sig_atomic_t t1948_done;
static uintptr_t t1948_pc;
static int t1948_read(uint64_t off,void *dst,size_t n) {
 if(!wrange(off,n,LIFT_GUEST_SIZE))return 0;
 struct iovec local={dst,n},remote={guest+off,n};
 ssize_t got=process_vm_readv(getpid(),&local,1,&remote,1,0);
 if(got==(ssize_t)n)return 1;
 if(got<0 && errno==ENOSYS) { int fd=open("/proc/self/mem",O_RDONLY);if(fd<0)return 0;got=pread(fd,dst,n,(off_t)(uintptr_t)(guest+off));close(fd);return got==(ssize_t)n; }
 return 0;
}
static void wjson_string(FILE *f,const char *s) {
 fputc('"',f);for(const unsigned char *p=(const unsigned char*)s;*p;p++) {
  if(*p=='"'||*p=='\\') {fputc('\\',f);fputc(*p,f);}
  else if(*p<32)fprintf(f,"\\u%04x",*p);else fputc(*p,f);
 }fputc('"',f);
}
static void t1948_trap(int sig,siginfo_t *si,void *v) {
 (void)sig;(void)si;ucontext_t *u=v;
 if(u->uc_mcontext.pc!=t1948_pc || u->uc_mcontext.regs[28]!=(uintptr_t)guest) _exit(148);
 uint64_t sp=u->uc_mcontext.regs[26],target=0;
 if(!t1948_read(sp,&target,8)) _exit(149);
 /* Emulate exactly the replaced LDR X16,[X28,X26]; preserve every other register and NZCV. */
 u->uc_mcontext.regs[16]=target;u->uc_mcontext.pc+=4;
 uint32_t eax=u->uc_mcontext.regs[19];uint64_t world=0;
 if(!t1948_read(0x275a880,&world,8)) _exit(150);
 dprintf(1,"T1948_RETURN guest_pc=0xcb0f20 eax=%u W=0x%llx host_pc=0x%llx\n",eax,(unsigned long long)world,(unsigned long long)t1948_pc);
 struct world_result r=wdecode(t1948_read,LIFT_GUEST_SIZE,world);
 const char *root=r.valid?r.nodes[r.count-1].name:"";
 int match=eax==1 && r.valid && !strcmp(root,"MapNOR01");
 if(match) {char *script=getenv("ME1_PAD_SCRIPT");if(script)*script=0;t1948_done=1;}
 FILE *f=fopen("world-witness.jsonl","a");if(!f)_exit(151);
 fprintf(f,"{\"eax\":%u,\"guest_pc\":\"0xcb0f20\",\"W\":\"0x%llx\",\"valid\":%s,\"root_matches_MapNOR01\":%s,\"error\":",eax,(unsigned long long)world,r.valid?"true":"false",match?"true":"false");wjson_string(f,r.error);fprintf(f,",\"nodes\":[");
 for(unsigned i=0;i<r.count;i++) {
  struct wnode *n=&r.nodes[i];if(i)fputc(',',f);
  fprintf(f,"{\"object\":\"0x%llx\",\"outer\":\"0x%llx\",\"id\":%u,\"number\":%u,\"entry\":\"0x%llx\",\"name\":",(unsigned long long)n->object,(unsigned long long)n->outer,n->id,n->number,(unsigned long long)n->entry);wjson_string(f,n->name);fputc('}',f);
 }
 fprintf(f,"]}\n");fclose(f);
 dprintf(1,"T1948_IDENTITY valid=%d root=%s match=%d error=%s script=%s await_neutral_pad=%d\n",r.valid,root,match,r.error,match?"disabled":"continues",match);
}
static void t1948_timeout(void) {
 uint64_t world=0;if(!t1948_read(0x275a880,&world,8)) {dprintf(1,"T1948_CUT world_unreadable success_observed=0\n");return;}
 struct world_result r=wdecode(t1948_read,LIFT_GUEST_SIZE,world);
 char *script=getenv("ME1_PAD_SCRIPT");if(script)*script=0;
 dprintf(1,"T1948_CUT W=0x%llx valid=%d error=%s success_observed=%d script=disabled\n",(unsigned long long)world,r.valid,r.error,(int)t1948_done);
 for(unsigned i=0;i<r.count;i++)dprintf(1,"T1948_CUT_NODE index=%u object=0x%llx outer=0x%llx id=%u number=%u name=%s\n",i,(unsigned long long)r.nodes[i].object,(unsigned long long)r.nodes[i].outer,r.nodes[i].id,r.nodes[i].number,r.nodes[i].name);
}
static int t1948_install(void) {
 const char *s=getenv("ME1_T1948_RET_PC");if(!s)return 1;t1948_pc=strtoull(s,0,0);
 uint32_t *p=(uint32_t*)t1948_pc;
 if(!t1948_pc || (t1948_pc&3)||*p!=0xf87a6b90u)return 2;
 struct sigaction sa={0};sa.sa_sigaction=t1948_trap;sa.sa_flags=SA_SIGINFO;sigemptyset(&sa.sa_mask);
 if(sigaction(SIGTRAP,&sa,0))return 3;
 uintptr_t page=t1948_pc&~(uintptr_t)(getpagesize()-1);
 if(mprotect((void*)page,getpagesize(),PROT_READ|PROT_WRITE|PROT_EXEC))return 4;
 *p=0xd4200000;__builtin___clear_cache((char*)p,(char*)(p+1));
 if(mprotect((void*)page,getpagesize(),PROT_READ|PROT_EXEC))return 5;
 dprintf(1,"T1948_ARMED guest_pc=0xcb0f20 host_pc=0x%llx original=f87a6b90 replacement=brk0 eax=x19\n",(unsigned long long)t1948_pc);return 0;
}
