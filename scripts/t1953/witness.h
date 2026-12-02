#include <sys/mman.h>
#include <sys/uio.h>
#include <fcntl.h>
#include <errno.h>
#include "decode.h"
extern int me1_current_slot(void);
static volatile sig_atomic_t t1948_done;
static unsigned t1953_order, t1953_neutral;
struct t1953_site {uintptr_t pc; uint32_t original; unsigned guest_pc;};
static struct t1953_site t1953_sites[16];
static unsigned t1953_site_count;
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
/* Read-only snapshots: never infer a pawn from LocalPlayer+0x70. */
static uint64_t t1953_q(uint64_t a) {uint64_t x=0;t1948_read(a,&x,8);return x;}
static void t1953_dump(FILE *f,const char *label,uint64_t a,size_t n) {
 unsigned char bytes[1536];if(n>sizeof bytes)n=sizeof bytes;
 fprintf(f,",\"%s\":{\"address\":\"0x%llx\",\"readable\":",label,(unsigned long long)a);
 int ok=t1948_read(a,bytes,n);fprintf(f,"%s,\"hex\":\"",ok?"true":"false");
 if(ok)for(size_t i=0;i<n;i++)fprintf(f,"%02x",bytes[i]);fprintf(f,"\"}");
}
static void t1953_snapshot(unsigned pc,ucontext_t *u) {
 FILE *f=fopen("application-witness.jsonl","a");if(!f)_exit(153);
 uint64_t world=t1953_q(0x275a880),manager=t1953_q(0x27569a8),source=t1953_q(manager+0x1f0);
 uint64_t rbp=u?u->uc_mcontext.regs[25]:0;
 fprintf(f,"{\"order\":%u,\"slot\":%d,\"guest_pc\":\"0x%x\",\"world\":\"0x%llx\",\"manager\":\"0x%llx\",\"source\":\"0x%llx\",\"neutral_count\":%u,\"registers\":[",++t1953_order,me1_current_slot(),pc,(unsigned long long)world,(unsigned long long)manager,(unsigned long long)source,t1953_neutral);
 if(u)for(int i=0;i<31;i++)fprintf(f,"%s\"0x%llx\"",i?",":"",(unsigned long long)u->uc_mcontext.regs[i]);fprintf(f,"]");
 t1953_dump(f,"source_bytes",source,0x500);
 if(source)for(unsigned off=0x300;off<0x400;off+=16) {char label[32];snprintf(label,sizeof label,"source_indirect_%x",off);t1953_dump(f,label,t1953_q(source+off),128);}
 if(rbp) {t1953_dump(f,"frame",rbp-0x170,0x170);uint64_t arg=t1953_q(rbp-0x108);t1953_dump(f,"url_argument",arg,256);t1953_dump(f,"url_argument_text",t1953_q(arg),256);uint64_t original=t1953_q(rbp-0x100);t1953_dump(f,"original_url",original+0x880,0xc0);uint64_t options=t1953_q(original+0x918);t1953_dump(f,"url_options",options,256);for(int i=0;i<8;i++){char label[32];snprintf(label,sizeof label,"url_option_%d",i);t1953_dump(f,label,t1953_q(options+16*i),128);}}
 if(u){t1953_dump(f,"r15_source",u->uc_mcontext.regs[15],0x500);t1953_dump(f,"rbx_destination",u->uc_mcontext.regs[20],0xc0);}
 fprintf(f,"}\n");fclose(f);dprintf(1,"T1953_EVENT order=%u slot=%d guest_pc=0x%x W=0x%llx source=0x%llx neutral=%u\n",t1953_order,me1_current_slot(),pc,(unsigned long long)world,(unsigned long long)source,t1953_neutral);
}
/* Supported displacement is only MOVZ (32/64) or ORR Xd,XZR,Xm (MOV).
 * Neither writes NZCV or memory; all other instructions fail closed. */
static int t1953_emulate(ucontext_t *u,uint32_t op) {
 unsigned rd=op&31;if(rd==31)return 0;
 if((op&0x7f800000u)==0x52800000u){uint64_t v=(uint64_t)((op>>5)&65535)<<(((op>>21)&3)*16);if(!(op>>31))v=(uint32_t)v;u->uc_mcontext.regs[rd]=v;}
 else if((op&0xffe0ffe0u)==0xaa0003e0u) {unsigned rm=(op>>16)&31;u->uc_mcontext.regs[rd]=rm==31?0:u->uc_mcontext.regs[rm];}
 else return 0;
 u->uc_mcontext.pc+=4;return 1;
}
static void t1948_trap(int sig,siginfo_t *si,void *v) {
 (void)sig;(void)si;ucontext_t *u=v;
 for(unsigned i=0;i<t1953_site_count;i++)if(u->uc_mcontext.pc==t1953_sites[i].pc){if(u->uc_mcontext.regs[28]!=(uintptr_t)guest)_exit(154);t1953_snapshot(t1953_sites[i].guest_pc,u);if(!t1953_emulate(u,t1953_sites[i].original))_exit(155);return;}
 if(u->uc_mcontext.pc!=t1948_pc || u->uc_mcontext.regs[28]!=(uintptr_t)guest) _exit(148);
 uint64_t sp=u->uc_mcontext.regs[26],target=0;
 if(!t1948_read(sp,&target,8)) _exit(149);
 /* Emulate exactly the replaced LDR X16,[X28,X26]; preserve every other register and NZCV. */
 u->uc_mcontext.regs[16]=target;u->uc_mcontext.pc+=4;
 t1953_snapshot(0xcb0f20,u);
 uint32_t eax=u->uc_mcontext.regs[19];uint64_t world=0;
 if(!t1948_read(0x275a880,&world,8)) _exit(150);
 dprintf(1,"T1948_RETURN guest_pc=0xcb0f20 eax=%u W=0x%llx host_pc=0x%llx\n",eax,(unsigned long long)world,(unsigned long long)t1948_pc);
 struct world_result r=wdecode(t1948_read,LIFT_GUEST_SIZE,world);
 const char *root=r.valid?r.nodes[r.count-1].name:"";
 int match=eax==1 && r.valid && !strcmp(root,"MapNOR01");
 int candidate=eax==1 && r.valid && !strcmp(root,"BIOA_PRO00");
 if(match || candidate) {char *script=getenv("ME1_PAD_SCRIPT");if(script)*script=0;t1948_done=1;}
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
 const char *sites=getenv("ME1_T1953_SITES");
 if(sites && *sites){char *copy=strdup(sites),*save=0;for(char *tok=strtok_r(copy,",",&save);tok;tok=strtok_r(0,",",&save)){
 unsigned long long pc;unsigned op,gpc;if(t1953_site_count>=16||sscanf(tok,"%llx:%x:%x",&pc,&op,&gpc)!=3)return 6;
 ucontext_t test={0};if(!t1953_emulate(&test,op))return 7;
 t1953_sites[t1953_site_count++]=(struct t1953_site){(uintptr_t)pc,op,gpc};}free(copy);}

 const char *s=getenv("ME1_T1948_RET_PC");if(!s)return 1;t1948_pc=strtoull(s,0,0);
 uint32_t *p=(uint32_t*)t1948_pc;
 if(!t1948_pc || (t1948_pc&3)||*p!=0xf87a6b90u)return 2;
 struct sigaction sa={0};sa.sa_sigaction=t1948_trap;sa.sa_flags=SA_SIGINFO;sigemptyset(&sa.sa_mask);
 if(sigaction(SIGTRAP,&sa,0))return 3;
 uintptr_t page=t1948_pc&~(uintptr_t)(getpagesize()-1);
 if(mprotect((void*)page,getpagesize(),PROT_READ|PROT_WRITE|PROT_EXEC))return 4;
 *p=0xd4200000;__builtin___clear_cache((char*)p,(char*)(p+1));
 if(mprotect((void*)page,getpagesize(),PROT_READ|PROT_EXEC))return 5;
 for(unsigned i=0;i<t1953_site_count;i++) {
  struct t1953_site *s=&t1953_sites[i];uint32_t *p=(uint32_t*)s->pc;if(!s->pc||(s->pc&3)||*p!=s->original)return 8;
  uintptr_t pg=s->pc&~(uintptr_t)(getpagesize()-1);if(mprotect((void*)pg,getpagesize(),PROT_READ|PROT_WRITE|PROT_EXEC))return 9;
  *p=0xd4200000;__builtin___clear_cache((char*)p,(char*)(p+1));if(mprotect((void*)pg,getpagesize(),PROT_READ|PROT_EXEC))return 10;
  dprintf(1,"T1953_ARMED guest_pc=0x%x host_pc=0x%llx original=%08x\n",s->guest_pc,(unsigned long long)s->pc,s->original);
 }
 dprintf(1,"T1948_ARMED guest_pc=0xcb0f20 host_pc=0x%llx original=f87a6b90 replacement=brk0 eax=x19\n",(unsigned long long)t1948_pc);return 0;
}
