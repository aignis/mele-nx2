#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <signal.h>
#include <ucontext.h>
#include <sys/syscall.h>
#include <sys/uio.h>
#include <dirent.h>
#include <fcntl.h>
#include <stdlib.h>
#include <errno.h>
extern uint8_t *guest;
#define TN 65536u
struct task {uint64_t object,buf,parent;uint32_t input,output,own,stage;uint64_t tid;};
static struct task tasks[TN];
static uint64_t enqueued,entered,decomp_in,decomp_out,finished,freed,missing,overflow,reused,read_fail,bad_order;
struct buffer_link{uint64_t buffer;uint32_t index;};
static struct buffer_link buffer_links[TN];
static unsigned gate,ready;
static __thread uint64_t active;
static void lock(void){while(__atomic_exchange_n(&gate,1,__ATOMIC_ACQUIRE)){} }
static void unlock(void){__atomic_store_n(&gate,0,__ATOMIC_RELEASE);}
static int rd(uint64_t a,void*p,size_t n){if(a>0x140000000ull-n)return 0;struct iovec x={p,n},y={guest+a,n};ssize_t got=process_vm_readv(getpid(),&x,1,&y,1,0);if(got<0&&errno==ENOSYS){int fd=open("/proc/self/mem",O_RDONLY);if(fd>=0){got=pread(fd,p,n,(off_t)(uintptr_t)(guest+a));close(fd);}}return got==(ssize_t)n;}
static uint64_t q(uint64_t a){uint64_t v=0;if(!rd(a,&v,8))read_fail++;return v;}
static int32_t i32(uint64_t a){int32_t v=0;if(!rd(a,&v,4))read_fail++;return v;}
static struct task*find(uint64_t a,int create){unsigned i=(unsigned)((a>>4)*2654435761u)&(TN-1);for(unsigned n=0;n<TN;n++,i=(i+1)&(TN-1)){if(tasks[i].object==a)return &tasks[i];if(!tasks[i].object){if(create){tasks[i].object=a;return &tasks[i];}return 0;}}overflow++;return 0;}
static unsigned bucket(uint64_t a){return (unsigned)((a>>4)*2654435761u)&(TN-1);}
static void bind_buffer(struct task*t){if(!t->own||!t->buf)return;unsigned k=bucket(t->buf);for(unsigned n=0;n<TN;n++,k=(k+1)&(TN-1)){struct buffer_link*b=&buffer_links[k];if(!b->buffer||b->buffer==t->buf){b->buffer=t->buf;b->index=t-tasks;return;}}overflow++;}
static void detail(const char *event,struct task*t){dprintf(1,"T1964_TASK event=%s object=0x%llx buffer=0x%llx parent38=0x%llx own40=%u input=%u output=%u stage=%u tid=%llu\n",event,(unsigned long long)t->object,(unsigned long long)t->buf,(unsigned long long)t->parent,t->own,t->input,t->output,t->stage,(unsigned long long)t->tid);}
static void summary(const char*phase){
 uint64_t waiting=0,running=0,done_live=0,waiting_bytes=0,running_bytes=0,done_bytes=0;
 for(unsigned j=0;j<TN;j++){struct task*t=&tasks[j];if(!t->object)continue;if(!(t->stage&2)){waiting++;if(t->own)waiting_bytes+=t->input;}else if(!(t->stage&8)){running++;if(t->own)running_bytes+=t->input;}else if(t->own&&!(t->stage&16)){done_live++;done_bytes+=t->input;}}
 uint64_t pool=q(0x2777038);int valid=pool&&pool<0x140000000ull-0x40;
 dprintf(1,"T1964_PROGRESS phase=%s enqueue=%llu enter=%llu decomp_in=%llu decomp_out=%llu finish=%llu freed=%llu waiting=%llu running=%llu done_live=%llu waiting_bytes=%llu running_bytes=%llu done_bytes=%llu missing=%llu overflow=%llu reused=%llu read_fail=%llu bad_order=%llu P=0x%llx pending=%d idle=%d\n",phase,(unsigned long long)enqueued,(unsigned long long)entered,(unsigned long long)decomp_in,(unsigned long long)decomp_out,(unsigned long long)finished,(unsigned long long)freed,(unsigned long long)waiting,(unsigned long long)running,(unsigned long long)done_live,(unsigned long long)waiting_bytes,(unsigned long long)running_bytes,(unsigned long long)done_bytes,(unsigned long long)missing,(unsigned long long)overflow,(unsigned long long)reused,(unsigned long long)read_fail,(unsigned long long)bad_order,(unsigned long long)pool,valid?i32(pool+0x10):-1,valid?i32(pool+0x30):-1);
}
int t1964_task_event(unsigned pc,void*v){
 if(pc!=0x6dd580&&pc!=0x6dd4d4&&pc!=0x6de8e1&&pc!=0x769ae1&&pc!=0x769cf8&&pc!=0x6de904&&pc!=0x6de9e3)return 0;
 int saved=errno;ucontext_t*u=v;lock();struct task*t=0;uint64_t object;
 if(pc==0x6dd580||pc==0x6dd4d4||pc==0x6de8e1){object=u->uc_mcontext.regs[pc==0x6de8e1?24:19];t=find(object,1);
  if(t&&(pc!=0x6de8e1)){if(t->stage){if(!(t->stage&8))bad_order++;reused++;}*t=(struct task){object,q(object+0x20),q(object+0x38),(uint32_t)i32(object+0x2c),(uint32_t)i32(object+0x28),(uint32_t)i32(object+0x40),1,0};bind_buffer(t);enqueued++;if(enqueued<=8||enqueued%256==0){detail("enqueue",t);summary("enqueue");}}
  else if(t){if(!(t->stage&1))missing++;t->stage|=2;t->tid=syscall(SYS_gettid);active=object;entered++;if(entered<=8||entered%256==0){detail("enter",t);summary("enter");}}
 }else if(pc==0x769ae1){decomp_in++;}
 else if(pc==0x769cf8){decomp_out++;}
 else {t=find(active,0);if(!t)missing++;else if(pc==0x6de904){t->stage|=4;if(decomp_out<=8)detail(u->uc_mcontext.regs[19]?"decomp_success":"decomp_failure",t);}else{if(!(t->stage&4))bad_order++;t->stage|=8;finished++;if(finished<=8||finished%256==0){detail("finish",t);summary("finish");}active=0;}}
 unlock();errno=saved;return 1;
}
void t1964_task_free(uint64_t p){
 int saved=errno;lock();unsigned k=bucket(p);for(unsigned n=0;n<TN;n++,k=(k+1)&(TN-1)){struct buffer_link*b=&buffer_links[k];if(!b->buffer)break;if(b->buffer==p){struct task*t=&tasks[b->index];if(t->buf==p&&t->own&&!(t->stage&16)){if(!(t->stage&8))bad_order++;t->stage|=16;freed++;if(freed<=8||freed%256==0)detail("free",t);}break;}}unlock();errno=saved;
}
static char*tx(char*p,const char*s){while(*s)*p++=*s++;return p;}
static char*hx(char*p,uint64_t v){p=tx(p,"0x");for(int k=60;k>=0;k-=4)*p++="0123456789abcdef"[(v>>k)&15];return p;}
static void sample(int sig,siginfo_t*si,void*v){(void)sig;(void)si;int saved=errno;ucontext_t*u=v;char b[512],*p=b;p=tx(p,"T1964_THREAD_PC tid=");p=hx(p,syscall(SYS_gettid));p=tx(p," host_pc=");p=hx(p,u->uc_mcontext.pc);p=tx(p," rsp=");p=hx(p,u->uc_mcontext.regs[26]);p=tx(p," rbp=");p=hx(p,u->uc_mcontext.regs[25]);p=tx(p," rdi=");p=hx(p,u->uc_mcontext.regs[24]);p=tx(p," rbx=");p=hx(p,u->uc_mcontext.regs[20]);p=tx(p," active=");p=hx(p,active);*p++='\n';ssize_t ignored=write(1,b,p-b);(void)ignored;errno=saved;}
int t1964_task_init(void){struct sigaction old,sa={0};if(sigaction(SIGUSR2,0,&old)||old.sa_handler!=SIG_DFL)return 0;sa.sa_sigaction=sample;sa.sa_flags=SA_SIGINFO;sigemptyset(&sa.sa_mask);if(sigaction(SIGUSR2,&sa,0))return 0;ready=1;dprintf(1,"T1964_READY task_slots=%u core=unchanged no_early_release=1\n",TN);return 1;}
void t1964_task_dump(const char*phase,int signals){
 int saved=errno;lock();summary(phase);uint64_t pool=q(0x2777038);if(pool&&pool<0x140000000ull-0x40){dprintf(1,"T1964_POOL P=0x%llx pending_ptr=0x%llx pending=%d workers_ptr=0x%llx workers=%d idle_ptr=0x%llx idle=%d\n",(unsigned long long)pool,(unsigned long long)q(pool+8),i32(pool+0x10),(unsigned long long)q(pool+0x18),i32(pool+0x20),(unsigned long long)q(pool+0x28),i32(pool+0x30));int n=i32(pool+0x10);uint64_t arr=q(pool+8);for(int k=0;k<n&&k<8;k++){uint64_t obj=q(arr+8*k);struct task*t=find(obj,0);if(t)detail("pending_sample",t);else dprintf(1,"T1964_PENDING object=0x%llx tracked=0\n",(unsigned long long)obj);}}
 unsigned shown=0;for(unsigned j=0;j<TN&&shown<16;j++)if(tasks[j].object&&(tasks[j].stage&2)&&!(tasks[j].stage&8)){detail("active_at_reject",&tasks[j]);shown++;}unlock();
 if(signals&&ready){DIR*d=opendir("/proc/self/task");struct dirent*e;while(d&&(e=readdir(d))){long tid=strtol(e->d_name,0,10);if(!tid)continue;char path[128],b[1024];snprintf(path,sizeof path,"/proc/self/task/%ld/stat",tid);int fd=open(path,O_RDONLY);ssize_t n=fd<0?-1:read(fd,b,sizeof b-1);if(fd>=0)close(fd);if(n>0){b[n]=0;dprintf(1,"T1964_OS_STAT %s",b);}snprintf(path,sizeof path,"/proc/self/task/%ld/wchan",tid);fd=open(path,O_RDONLY);n=fd<0?-1:read(fd,b,sizeof b-1);if(fd>=0)close(fd);if(n>=0){b[n]=0;dprintf(1,"T1964_OS_WAIT tid=%ld wchan=%s\n",tid,b);}syscall(SYS_tgkill,getpid(),tid,SIGUSR2);}if(d)closedir(d);}
 errno=saved;
}
