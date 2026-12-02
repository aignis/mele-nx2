extern int t1964_task_event(unsigned,void*);
extern int t1964_task_init(void);
extern void t1964_cut(const char *);
#include <sys/mman.h>
#include <sys/uio.h>
#include <fcntl.h>
#include <errno.h>
#include "decode.h"
#include <time.h>
extern int me1_current_slot(void);
static volatile sig_atomic_t t1948_done;
static unsigned t1957_order, t1957_neutral;
struct t1957_site {uintptr_t pc; uint32_t original; unsigned guest_pc;};
static struct t1957_site t1957_sites[16];
static unsigned t1957_site_count;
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
static uint64_t t1957_q(uint64_t a) {uint64_t x=0;t1948_read(a,&x,8);return x;}
static void t1957_dump(FILE *f,const char *label,uint64_t a,size_t n) {
 unsigned char bytes[1536];if(n>sizeof bytes)n=sizeof bytes;
 fprintf(f,",\"%s\":{\"address\":\"0x%llx\",\"readable\":",label,(unsigned long long)a);
 int ok=t1948_read(a,bytes,n);fprintf(f,"%s,\"hex\":\"",ok?"true":"false");
 if(ok)for(size_t i=0;i<n;i++)fprintf(f,"%02x",bytes[i]);fprintf(f,"\"}");
}
#include "state.h"
static void t1957_snapshot(unsigned pc,ucontext_t *u) {
 t1984_state(pc,1);
 char phase[64];snprintf(phase,sizeof phase,"guest_0x%x",pc);t1964_cut(phase);
 FILE *f=fopen("application-witness.jsonl","a");if(!f)_exit(153);
 uint64_t world=t1957_q(0x275a880),manager=t1957_q(0x27569a8),source=t1957_q(manager+0x1f0);
 uint64_t rbp=u?u->uc_mcontext.regs[25]:0;
 fprintf(f,"{\"order\":%u,\"slot\":%d,\"guest_pc\":\"0x%x\",\"world\":\"0x%llx\",\"manager\":\"0x%llx\",\"source\":\"0x%llx\",\"neutral_count\":%u,\"registers\":[",++t1957_order,me1_current_slot(),pc,(unsigned long long)world,(unsigned long long)manager,(unsigned long long)source,t1957_neutral);
 if(u)for(int i=0;i<31;i++)fprintf(f,"%s\"0x%llx\"",i?",":"",(unsigned long long)u->uc_mcontext.regs[i]);fprintf(f,"]");
 t1957_dump(f,"source_bytes",source,0x500);
 t1957_dump(f,"source_array_358",t1957_q(source+0x358),1536);
 if(source)for(unsigned off=0x300;off<0x400;off+=8) {char label[32];snprintf(label,sizeof label,"source_indirect_%x",off);t1957_dump(f,label,t1957_q(source+off),128);}
 if(rbp) {t1957_dump(f,"frame",rbp-0x170,0x170);uint64_t arg=t1957_q(rbp-0x108);t1957_dump(f,"url_argument",arg,256);t1957_dump(f,"url_argument_text",t1957_q(arg),256);uint64_t original=t1957_q(rbp-0x100);t1957_dump(f,"original_url",original+0x880,0xc0);uint64_t options=t1957_q(original+0x918);t1957_dump(f,"url_options",options,256);for(int i=0;i<8;i++){char label[32];snprintf(label,sizeof label,"url_option_%d",i);t1957_dump(f,label,t1957_q(options+16*i),128);}}
 if(u){t1957_dump(f,"r15_source",u->uc_mcontext.regs[15],0x500);t1957_dump(f,"rbx_destination",u->uc_mcontext.regs[20],0xc0);}
 fprintf(f,"}\n");fclose(f);dprintf(1,"T1957_EVENT order=%u slot=%d guest_pc=0x%x W=0x%llx source=0x%llx neutral=%u\n",t1957_order,me1_current_slot(),pc,(unsigned long long)world,(unsigned long long)source,t1957_neutral);
}
/* Observation-only extension: BIOA neutral reads cannot end a restoration test.
 * Require the same decoded Normandy world and neutral pad over 30 wall seconds. */
static void t1966_check_stability(void) {
 static uint64_t same_world;static time_t since;struct timespec now;
 uint64_t world=t1957_q(0x275a880);struct world_result r=wdecode(t1948_read,LIFT_GUEST_SIZE,world);
 const char *root=r.valid?r.nodes[r.count-1].name:"";
 if(clock_gettime(CLOCK_MONOTONIC,&now))return;
 if(!r.valid || strcmp(root,"MapNOR01")){same_world=0;since=0;return;}
 if(same_world!=world){same_world=world;since=now.tv_sec;dprintf(1,"T1966_NORMANDY_CANDIDATE W=0x%llx neutral=%u\n",(unsigned long long)world,t1957_neutral);return;}
 if(now.tv_sec-since<30)return;
 t1957_snapshot(0,0);
 FILE *f=fopen("normandy-stability.json","w");if(!f)_exit(156);
 fprintf(f,"{\"world\":\"0x%llx\",\"root\":\"MapNOR01\",\"elapsed_seconds\":%lld,\"neutral_count\":%u,\"script_disabled\":true}\n",(unsigned long long)world,(long long)(now.tv_sec-since),t1957_neutral);fclose(f);
 dprintf(1,"T1966_STABLE W=0x%llx elapsed=%lld neutral=%u\n",(unsigned long long)world,(long long)(now.tv_sec-since),t1957_neutral);_exit(0);
}
/* Supported displacement is only MOVZ (32/64) or ORR Xd,XZR,Xm (MOV).
 * Neither writes NZCV or memory; all other instructions fail closed. */
static int t1957_emulate(ucontext_t *u,uint32_t op) {
 unsigned rd=op&31;if(rd==31)return 0;
 if((op&0x7f800000u)==0x52800000u){uint64_t v=(uint64_t)((op>>5)&65535)<<(((op>>21)&3)*16);if(!(op>>31))v=(uint32_t)v;u->uc_mcontext.regs[rd]=v;}
 else if((op&0xffe0ffe0u)==0xaa0003e0u) {unsigned rm=(op>>16)&31;u->uc_mcontext.regs[rd]=rm==31?0:u->uc_mcontext.regs[rm];}
 else return 0;
 u->uc_mcontext.pc+=4;return 1;
}
/* Rejection path uses a pre-opened descriptor and write only for emission.
 * It never changes context, advances PC or weakens a guard. */
static int t1957_guard_fd=-1;
static char *t1957_text(char *p,const char *s){while(*s)*p++=*s++;return p;}
static char *t1957_hex(char *p,uint64_t v){const char *h="0123456789abcdef";p=t1957_text(p,"\"0x");for(int i=60;i>=0;i-=4)*p++=h[(v>>i)&15];*p++='"';return p;}
static void t1957_write(int fd,const char *p,size_t n){while(n){ssize_t k=write(fd,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return;p+=k;n-=k;}}
static void t1957_reject(int code,const char *reason,int sig,siginfo_t *si,ucontext_t *u){
 char b[4096],*p=b;
 p=t1957_text(p,"{\"event\":\"T1957_GUARD\",\"reason\":\"");p=t1957_text(p,reason);p=t1957_text(p,"\",\"exit\":");p=t1957_hex(p,code);
 #define FIELD(n,v) do {p=t1957_text(p,",\"" n "\":");p=t1957_hex(p,(uint64_t)(v));}while(0)
 FIELD("signal",sig);FIELD("si_code",si?si->si_code:0);FIELD("si_addr",si?(uintptr_t)si->si_addr:0);
 FIELD("pc",u->uc_mcontext.pc);FIELD("sp",u->uc_mcontext.sp);FIELD("pstate",u->uc_mcontext.pstate);
 FIELD("expected_ret_pc",t1948_pc);FIELD("guest_base",(uintptr_t)guest);FIELD("pid",getpid());
 p=t1957_text(p,",\"registers\":[");for(int j=0;j<31;j++){if(j)*p++=',';p=t1957_hex(p,u->uc_mcontext.regs[j]);}*p++=']';
 /* Fault-tolerant instruction window: no dereference of an unknown PC. */
 unsigned char bytes[32];struct iovec local={bytes,sizeof bytes},remote={(void*)(uintptr_t)(u->uc_mcontext.pc-16),sizeof bytes};
 ssize_t n=process_vm_readv(getpid(),&local,1,&remote,1,0);FIELD("code_bytes_read",n);
 p=t1957_text(p,",\"code_hex\":\"");if(n>0)for(ssize_t j=0;j<n;j++){*p++="0123456789abcdef"[bytes[j]>>4];*p++="0123456789abcdef"[bytes[j]&15];}p=t1957_text(p,"\"}\n");
 #undef FIELD
 if(t1957_guard_fd>=0)t1957_write(t1957_guard_fd,b,p-b);t1957_write(2,b,p-b);_exit(code);
}
static void t1948_trap(int sig,siginfo_t *si,void *v) {
 ucontext_t *u=v;
 for(unsigned i=0;i<t1957_site_count;i++)if(u->uc_mcontext.pc==t1957_sites[i].pc){if(u->uc_mcontext.regs[28]!=(uintptr_t)guest)t1957_reject(154,"application_guest_base_mismatch",sig,si,u);if(!t1964_task_event(t1957_sites[i].guest_pc,u))t1957_snapshot(t1957_sites[i].guest_pc,u);if(!t1957_emulate(u,t1957_sites[i].original))t1957_reject(155,"unsupported_displaced_opcode",sig,si,u);return;}
 if(u->uc_mcontext.pc!=t1948_pc) t1957_reject(148,"unexpected_pc",sig,si,u);
 if(u->uc_mcontext.regs[28]!=(uintptr_t)guest) t1957_reject(148,"return_guest_base_mismatch",sig,si,u);
 uint64_t sp=u->uc_mcontext.regs[26],target=0;
 if(!t1948_read(sp,&target,8)) t1957_reject(149,"unreadable_guest_stack",sig,si,u);
 /* Emulate exactly the replaced LDR X16,[X28,X26]; preserve every other register and NZCV. */
 u->uc_mcontext.regs[16]=target;u->uc_mcontext.pc+=4;
 t1957_snapshot(0xcb0f20,u);
 uint32_t eax=u->uc_mcontext.regs[19];uint64_t world=0;
 if(!t1948_read(0x275a880,&world,8)) t1957_reject(150,"unreadable_world_pointer",sig,si,u);
 dprintf(1,"T1948_RETURN guest_pc=0xcb0f20 eax=%u W=0x%llx host_pc=0x%llx\n",eax,(unsigned long long)world,(unsigned long long)t1948_pc);
 struct world_result r=wdecode(t1948_read,LIFT_GUEST_SIZE,world);
 const char *root=r.valid?r.nodes[r.count-1].name:"";
 t1964_cut(root);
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
 dprintf(1,"T1948_IDENTITY valid=%d root=%s match=%d error=%s script=%s await_neutral_pad=%d\n",r.valid,root,match,r.error,(match||candidate)?"disabled":"continues",(match||candidate));
}
static void t1948_timeout(void) {
 uint64_t world=0;if(!t1948_read(0x275a880,&world,8)) {dprintf(1,"T1948_CUT world_unreadable success_observed=0\n");return;}
 struct world_result r=wdecode(t1948_read,LIFT_GUEST_SIZE,world);
 char *script=getenv("ME1_PAD_SCRIPT");if(script)*script=0;
 dprintf(1,"T1948_CUT W=0x%llx valid=%d error=%s success_observed=%d script=disabled\n",(unsigned long long)world,r.valid,r.error,(int)t1948_done);
 for(unsigned i=0;i<r.count;i++)dprintf(1,"T1948_CUT_NODE index=%u object=0x%llx outer=0x%llx id=%u number=%u name=%s\n",i,(unsigned long long)r.nodes[i].object,(unsigned long long)r.nodes[i].outer,r.nodes[i].id,r.nodes[i].number,r.nodes[i].name);
}
static int t1948_install(void) {
 if(!t1964_task_init())return 12;
 t1957_guard_fd=open("trap-guard.jsonl",O_WRONLY|O_CREAT|O_APPEND,0600);if(t1957_guard_fd<0)return 11;
 dprintf(1,"T1957_GUARD_READY context=pc,sp,pstate,x0-x30,code reason=fail_closed\n");
 const char *sites=getenv("ME1_T1957_SITES");
 if(sites && *sites){char *copy=strdup(sites),*save=0;for(char *tok=strtok_r(copy,",",&save);tok;tok=strtok_r(0,",",&save)){
 unsigned long long pc;unsigned op,gpc;if(t1957_site_count>=16||sscanf(tok,"%llx:%x:%x",&pc,&op,&gpc)!=3)return 6;
 ucontext_t test={0};if(!t1957_emulate(&test,op))return 7;
 t1957_sites[t1957_site_count++]=(struct t1957_site){(uintptr_t)pc,op,gpc};}free(copy);}

 const char *s=getenv("ME1_T1948_RET_PC");if(!s)return 1;t1948_pc=strtoull(s,0,0);
 uint32_t *p=(uint32_t*)t1948_pc;
 if(!t1948_pc || (t1948_pc&3)||*p!=0xf87a6b90u)return 2;
 struct sigaction sa={0};sa.sa_sigaction=t1948_trap;sa.sa_flags=SA_SIGINFO;sigemptyset(&sa.sa_mask);
 if(sigaction(SIGTRAP,&sa,0))return 3;
 uintptr_t page=t1948_pc&~(uintptr_t)(getpagesize()-1);
 if(mprotect((void*)page,getpagesize(),PROT_READ|PROT_WRITE|PROT_EXEC))return 4;
 *p=0xd4200000;__builtin___clear_cache((char*)p,(char*)(p+1));
 if(mprotect((void*)page,getpagesize(),PROT_READ|PROT_EXEC))return 5;
 for(unsigned i=0;i<t1957_site_count;i++) {
  struct t1957_site *s=&t1957_sites[i];uint32_t *p=(uint32_t*)s->pc;if(!s->pc||(s->pc&3)||*p!=s->original)return 8;
  uintptr_t pg=s->pc&~(uintptr_t)(getpagesize()-1);if(mprotect((void*)pg,getpagesize(),PROT_READ|PROT_WRITE|PROT_EXEC))return 9;
  *p=0xd4200000;__builtin___clear_cache((char*)p,(char*)(p+1));if(mprotect((void*)pg,getpagesize(),PROT_READ|PROT_EXEC))return 10;
  dprintf(1,"T1957_ARMED guest_pc=0x%x host_pc=0x%llx original=%08x\n",s->guest_pc,(unsigned long long)s->pc,s->original);
 }
 dprintf(1,"T1948_ARMED guest_pc=0xcb0f20 host_pc=0x%llx original=f87a6b90 replacement=brk0 eax=x19\n",(unsigned long long)t1948_pc);return 0;
}
