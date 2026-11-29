/* Thor-only diagnostic. Principal-owned TLS; no lock, allocation or I/O per block.
 * Block samples associate the latest COMPLETED HLE, not a causal attribution.
 * HLE samples capture the return address from the existing args[7] ABI. */
#define _GNU_SOURCE
#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern unsigned char *guest;
extern int me1_current_slot(void);
#define N 32768u
struct Row {uint64_t pc,gret,result,count;const char *name;unsigned kind;};
static struct Row rows[N];
static uint64_t dropped;
static _Thread_local uint64_t block,lastret,lastgret,bc,hc;
static _Thread_local const char *last;
static _Thread_local int active;
static void add(unsigned kind,uint64_t pc,const char *name,uint64_t gret,uint64_t result){
 uint64_t h=(pc*0x9e3779b97f4a7c15ull)^((uintptr_t)name>>3)^gret^(result*17)^kind;
 for(unsigned n=0;n<N;n++,h++) {struct Row *r=&rows[h&(N-1)];
  if(!r->count){*r=(struct Row){pc,gret,result,1,name,kind};return;}
  if(r->pc==pc&&r->name==name&&r->gret==gret&&r->result==result&&r->kind==kind){r->count++;return;}
 }dropped++;
}
void t999_begin(void){bc=hc=0;last=0;lastgret=lastret=0;active=1;}
void t999_block(uint64_t pc){block=pc;if(active&&!(++bc&255))add(0,pc,last,lastgret,lastret);}
void t999_end(void){active=0;FILE*f=fopen("t999.tsv","w");if(!f)return;
 fprintf(f,"kind\tpc\thle\tgret\tresult\tsamples\n");
 for(unsigned i=0;i<N;i++){struct Row*r=&rows[i];if(r->count)fprintf(f,"%u\t%llx\t%s\t%llx\t%llx\t%llu\n",r->kind,(unsigned long long)r->pc,r->name?r->name:"-",(unsigned long long)r->gret,(unsigned long long)r->result,(unsigned long long)r->count);}
 fclose(f);dprintf(1,"T999_SAMPLE blocks=%llu hle=%llu block_stride=256 hle_stride=64 dropped=%llu scope=principal latest_completed_not_causal=1\n",(unsigned long long)bc,(unsigned long long)hc,(unsigned long long)dropped);
}
extern uint64_t t999_parent_hle(const char*,const uint64_t*,void*);
uint64_t __wrap_hle_dispatch_frame(const char*n,const uint64_t*a,void*r){
 extern void t1018_slow(void);t1018_slow();
 int recording=active&&me1_current_slot()==-1;
 uint64_t pc=block,gret=0;
 extern int t1018_read_guest(uint64_t,void*,size_t);
 if(recording)t1018_read_guest(a[7],&gret,8);
 uint64_t value=t999_parent_hle(n,a,r);
 if(recording){last=n;lastret=value;lastgret=gret;if(!(++hc&63))add(1,pc,n,gret,value);}
 return value;
}
