/* Thor-only bounded diagnostic. Explicit assembly snapshots, principal TLS ownership.
 * process_vm_readv(self) validates every read without dereferencing guest addresses.
 * Two equal reads detect observed instability, not all concurrent modifications. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
#include <fcntl.h>
#include <stddef.h>
#include <sys/uio.h>
#include <errno.h>
#define ARENA (3584ull*1024*1024)
#define CAP 32768
#define DEPTH 32
extern unsigned char *guest;
extern int me1_current_slot(void);
extern const char *me1_name_for(uint64_t);
typedef struct {uint64_t x[31],sp,nzcv,fpcr,fpsr,pad;unsigned char q[32][16];} Snap;
_Static_assert(sizeof(Snap)==800 && offsetof(Snap,q)==288,"snapshot ABI");
typedef struct {uint64_t object,vtable,target;uint32_t status,fd,b0,b4,b8,bc,a8,ac;int valid;} State;
typedef struct {uint64_t seq,kind,site,gret,result,args[3],rsp0,rsp1;const char *name;State before,after;int slow,retvalid,selected,classification;Snap regs;} Event;
static Event events[CAP];
static unsigned used,kind_used[3];
static uint64_t lost,unbalanced,reads_failed;
static pid_t self_pid;
static _Thread_local struct {unsigned depth,overflow;int active;uint64_t seq,count[3];Event stack[DEPTH];} tls;
__attribute__((constructor)) static void init(void){self_pid=getpid();}
int t1018_read_guest(uint64_t off,void*out,size_t n){
 unsigned char again[32];
 if(!guest||off<4096||n>sizeof again||off>=ARENA||n>ARENA-off||off>UINTPTR_MAX-(uintptr_t)guest||!self_pid){reads_failed++;return 0;}
 struct iovec remote={(void*)((uintptr_t)guest+off),n},local={out,n},second={again,n};
 if(process_vm_readv(self_pid,&local,1,&remote,1,0)!=(ssize_t)n||process_vm_readv(self_pid,&second,1,&remote,1,0)!=(ssize_t)n||memcmp(out,again,n)){reads_failed++;return 0;}return 1;
}
static State state(uint64_t obj,unsigned kind){
 State s={0};
 if(kind==0){if(obj>ARENA-0x4b0||!t1018_read_guest(obj+0x4a8,&obj,8))return s;}
 s.object=obj;
 if(obj<4096||obj>ARENA-0xc0)return s;
 if(!t1018_read_guest(obj,&s.vtable,8)||!t1018_read_guest(obj+0x38,&s.status,4)||!t1018_read_guest(obj+0x8c,&s.fd,4)||!t1018_read_guest(obj+0xb0,&s.b0,16)||!t1018_read_guest(obj+0xa8,&s.a8,8))return s;
 if(kind==0){if(s.vtable>ARENA-24||!t1018_read_guest(s.vtable+16,&s.target,8))return s;}
 s.valid=1;return s;
}
void t1018_begin(void){tls.active=1;}
void t1018_enter(const Snap*s,unsigned kind){
 if(!tls.active||me1_current_slot()!=-1)return;
 if(tls.depth==DEPTH){tls.overflow++;lost++;return;}
 Event*e=&tls.stack[tls.depth++];memset(e,0,sizeof *e);
 e->seq=++tls.seq;e->kind=kind;e->selected=!(tls.count[kind]++&(kind==1?15:255));
 if(!e->selected)return;
 e->regs=*s;e->rsp0=s->x[26];e->args[0]=s->x[24];e->args[1]=s->x[23];e->args[2]=s->x[22];
 e->retvalid=t1018_read_guest(e->rsp0,&e->gret,8);
 if(kind<2){e->site=kind?0x1619f30:0x736500;e->before=state(s->x[24],kind);}
 else {e->site=s->x[1];e->name=me1_name_for(e->site);}
}
void t1018_slow(void){if(tls.active&&tls.depth&&tls.stack[tls.depth-1].kind==2)tls.stack[tls.depth-1].slow=1;}
void t1018_leave(const Snap*s,unsigned kind){
 if(!tls.active||me1_current_slot()!=-1)return;
 if(tls.overflow){tls.overflow--;return;}
 if(!tls.depth){unbalanced++;return;}
 Event *e=&tls.stack[--tls.depth];if(e->kind!=kind){unbalanced++;return;}
 if(!e->selected)return;
 e->rsp1=s->x[26];e->result=s->x[19];
 if(kind<2){
  e->after=state(e->before.object,1);
  /* Same object, readable states, positive request. Positive bounded b0 delta
   * is observed reader consumption (a8 for resolved 6da3a0, b0 for 1619f30). Identical tuple is zero observed progress;
   * neither category proves why it happened nor excludes hidden work. */
  if((kind==1||e->before.target==0x1619f30||e->before.target==0x6da3a0)&&e->before.valid&&e->after.valid&&e->args[2]>0&&e->args[2]<=0x7fffffff){
   int memory_reader=kind==0&&e->before.target==0x6da3a0;
   int64_t delta=memory_reader?(int64_t)e->after.a8-e->before.a8:(int64_t)e->after.b0-e->before.b0;
   if(delta>0&&(uint64_t)delta<=e->args[2])e->classification=1;
   else if(!delta&&e->before.a8==e->after.a8&&e->before.ac==e->after.ac&&e->before.status==e->after.status&&e->before.fd==e->after.fd&&e->before.b4==e->after.b4&&e->before.b8==e->after.b8&&e->before.bc==e->after.bc)e->classification=2;
  }
 }
 if(used<CAP&&kind_used[kind]<CAP/3){events[used++]=*e;kind_used[kind]++;}else lost++;
}
void t1018_end(void){
 tls.active=0;FILE*f=fopen("t1018.tsv","w");if(!f){dprintf(1,"T1018_WRITE_FAILED errno=%d\n",errno);return;}
 fprintf(f,"seq\tkind\tsite\tname\tgret\tretvalid\tresult\tslow\trdi\trsi\trdx\trsp0\trsp1\tobject\tvalid0\tvalid1\tstatus0\tstatus1\tb0_0\tb0_1\tb4_0\tb4_1\tb8_0\tb8_1\tbc_0\tbc_1\tclass\tvtable\ttarget\tfd0\tfd1\ta8_0\ta8_1\tac_0\tac_1\n");
 for(unsigned i=0;i<used;i++){Event*e=&events[i];fprintf(f,"%llu\t%llu\t%llx\t%s\t%llx\t%d\t%llx\t%d\t%llx\t%llx\t%llx\t%llx\t%llx\t%llx\t%d\t%d\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%d\t%llx\t%llx\t%u\t%u\t%u\t%u\t%u\t%u\n",(unsigned long long)e->seq,(unsigned long long)e->kind,(unsigned long long)e->site,e->name?e->name:"-",(unsigned long long)e->gret,e->retvalid,(unsigned long long)e->result,e->slow,(unsigned long long)e->args[0],(unsigned long long)e->args[1],(unsigned long long)e->args[2],(unsigned long long)e->rsp0,(unsigned long long)e->rsp1,(unsigned long long)e->before.object,e->before.valid,e->after.valid,e->before.status,e->after.status,e->before.b0,e->after.b0,e->before.b4,e->after.b4,e->before.b8,e->after.b8,e->before.bc,e->after.bc,e->classification,(unsigned long long)e->before.vtable,(unsigned long long)e->before.target,e->before.fd,e->after.fd,e->before.a8,e->after.a8,e->before.ac,e->after.ac);}
 FILE *raw=fopen("t1018-regs.bin","wb");int raw_error=!raw;
 if(raw){for(unsigned i=0;i<used;i++)if(fwrite(&events[i].regs,sizeof(Snap),1,raw)!=1)raw_error=1;raw_error|=fclose(raw)!=0;}
 int io=raw_error|ferror(f);io|=fclose(f)!=0;
 dprintf(1,"T1018_STATE rows=%u lost=%llu unbalanced=%llu pending=%u failed_reads=%llu reader_pid=%d io_error=%d strides=256,16,256\n",used,(unsigned long long)lost,(unsigned long long)unbalanced,tls.depth,(unsigned long long)reads_failed,self_pid,io);
}
