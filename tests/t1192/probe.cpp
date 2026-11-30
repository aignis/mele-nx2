#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/auxv.h>
#include <asm/hwcap.h>
#include <time.h>
#include <sched.h>
extern "C" {
void t1111_f_arm_core(uint64_t*,unsigned char*);
void t1111_f_cpp_arm_core(uint64_t*,unsigned char*);
void t1111_v_arm_core(uint64_t*,unsigned char*);
void t1111_v_cpp_arm_core(uint64_t*,unsigned char*);
unsigned lift_cpp_decode_flags_enabled=1;
void t1111_p_cpp_arm_core(uint64_t*,unsigned char*);
unsigned lift_cpp_decode_enabled, lift_cpp_decode_access_mode;
__thread unsigned char*lift_host_active_context_v2;
__thread unsigned char lift_host_main_context_v2[4096];
extern const unsigned lift_cpp_decode_rcpc_available=(getauxval(AT_HWCAP)&HWCAP_LRCPC)!=0&&!getenv("T1190_DISABLE_RCPC");
}
uint64_t coverage[186];
constexpr unsigned ARENA=0x2000000,TABLE=0x1d3da80,LOW=65536;
struct Write{uint64_t address,value;unsigned width;};
static Write aw[128],cw[128];static unsigned an,cn,case_id;static bool timing;
static void bad(const char*s){fprintf(stderr,"FAIL %s case=%u writes=%u/%u\n",s,case_id,an,cn);exit(3);}
void check_read(uint64_t a,unsigned n){if(a>=ARENA||n>ARENA-a)bad("read_bounds");}
void check_write(uint64_t a,unsigned n){check_read(a,n);if(!(a<LOW&&n<=LOW-a)&&!(a>=TABLE&&a+n<=TABLE+1024))bad("write_domain");}
static void record(Write*w,unsigned&count,uint64_t a,unsigned n,uint64_t v){check_write(a,n);if(count==128)bad("trace_capacity");w[count++]={a,n==8?v:v&((1ull<<(n*8))-1),n};}
void trace_cpp_write(uint64_t a,unsigned n,uint64_t v){record(cw,cn,a,n,v);}
extern "C" void trace_arm_write(uint64_t a,unsigned n,uint64_t v){record(aw,an,a,n,v);}
static uint64_t rng=0xa85b6921cd674301ull;
static uint64_t next(){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;return rng;}
static unsigned char*arena(){void*p=mmap(nullptr,ARENA+8192,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(p==MAP_FAILED)bad("mmap");auto*m=(unsigned char*)p+4096;if(mprotect(m,ARENA,PROT_READ|PROT_WRITE))bad("mprotect");return m;}
static void put(unsigned char*m,unsigned p,uint64_t v,unsigned n){memcpy(m+p,&v,n);}
static const unsigned gpr[]={8,9,10,11,12,13,14,15,19,20,21,22,23,24,25,26,27};
static void same(const uint64_t*a,const uint64_t*b,const unsigned char*ca,const unsigned char*cb){
 for(unsigned k:gpr)if(a[k]!=b[k]){fprintf(stderr,"reg%u %llx/%llx\n",k,(unsigned long long)a[k],(unsigned long long)b[k]);bad("gpr");}
 if(a[16]!=b[16])bad("return_rip");
 if(a[31]!=b[31]){fprintf(stderr,"nzcv %llx/%llx\n",(unsigned long long)a[31],(unsigned long long)b[31]);bad("NZCV");}
 if(memcmp(a+32,b+32,512))bad("SIMD");if(memcmp(ca,cb,160))bad("PF_AF_or_context");
}
static void setup(unsigned char*m,uint64_t*s,unsigned char*c,unsigned i){
 for(unsigned k=0;k<96;k++)s[k]=next();for(unsigned k=0;k<160;k++)c[k]=(unsigned char)next();
 for(unsigned k=0;k<LOW;k+=8)put(m,k,next(),8);
 for(unsigned k=0;k<1024;k+=4)put(m,TABLE+k,1024+(int(k%13)-6)*128,4);
 unsigned off=i&15,state=1024+off,stream=8192+((i>>4)&15),dest=16384+off,stack=60000+((i>>8)&15);
 if(i&4096){state=4096-16+off;stream=8192-2+((i>>4)&15);dest=16384-32+off;stack=61440-4+((i>>8)&15);}
 unsigned alias=(i>>6)%7;
 if(alias==1)dest=state;else if(alias==2)dest=state+8;else if(alias==3)dest=stream;else if(alias==4)dest=stream-32;else if(alias==5)dest=stack-16;else if(alias==6)dest=TABLE+64+(i&15);
 const uint32_t bits[]={0,1,2,7,8,9,10,11,15,16,31,32,33,63,64,0xffffffff};
 const uint32_t words[]={0,1,0xffffffff,0x80000001,0xaaaaaaaa,0x55555555,0x7fffffff,0x00000fff};
 s[22]=state;s[24]=dest;s[26]=stack;s[23]=(next()&0xffffffff00000000ull)|((i>>4)%25);s[31]=uint64_t(i&15)<<28;s[28]=(uintptr_t)m;
 put(m,state,words[(i>>7)%8],4);put(m,state+8,stream,8);put(m,state+16,bits[(i>>3)%16],4);put(m,stack,0x6da477,8);
 // Include sustained zero/one streams as well as random refill data.
 if((i%3)!=0)memset(m+stream,(i%3)==1?0:255,1024);
}
static uint64_t ns(){timespec t;clock_gettime(CLOCK_THREAD_CPUTIME_ID,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
static uint64_t digest=1469598103934665603ull;
static void hash(const void*p,unsigned n){auto*b=(const unsigned char*)p;for(unsigned i=0;i<n;i++){digest^=b[i];digest*=1099511628211ull;}}
int main(int argc,char**argv){
 if(argc<3||argc>4)return 2;lift_cpp_decode_access_mode=strtoul(argv[1],nullptr,10);lift_cpp_decode_enabled=strtoul(argv[2],nullptr,10);if(lift_cpp_decode_access_mode>2||lift_cpp_decode_enabled>1)return 2;
 printf("CONFIG mode=%u rcpc=%u enabled=%u frozen_before_guest=1\n",lift_cpp_decode_access_mode,lift_cpp_decode_rcpc_available,lift_cpp_decode_enabled);
 auto*ma=arena();auto*mb=arena();auto*mc=arena();alignas(16)uint64_t d[96];unsigned char cd[160];alignas(16)uint64_t a[96],b[96];unsigned char ca[160],cb[160];unsigned outputs[2]={};
 for(unsigned i=0;i<8192;i++){
  case_id=i;setup(ma,a,ca,i);memcpy(mb,ma,LOW);memcpy(mb+TABLE,ma+TABLE,1024);memcpy(b,a,sizeof a);b[28]=(uintptr_t)mb;memcpy(cb,ca,160);an=cn=0;
  t1111_v_arm_core(a,ca);t1111_v_cpp_arm_core(b,cb);same(a,b,ca,cb);
  if(memcmp(ma,mb,LOW)||memcmp(ma+TABLE,mb+TABLE,1024))bad("all_modified_memory");
  if(lift_cpp_decode_enabled){if(an!=cn)bad("write_count");for(unsigned k=0;k<an;k++)if(aw[k].address!=cw[k].address||aw[k].value!=cw[k].value||aw[k].width!=cw[k].width){fprintf(stderr,"write%u %llx/%llx val%llx/%llx size%u/%u\n",k,(unsigned long long)aw[k].address,(unsigned long long)cw[k].address,(unsigned long long)aw[k].value,(unsigned long long)cw[k].value,aw[k].width,cw[k].width);bad("ordered_writes");}}
  else if(cn||an%2)bad("off_trace");
  outputs[a[19]==1]++;
  for(unsigned k:gpr)hash(a+k,8);hash(a+16,8);hash(a+31,65*8);hash(ca,160);hash(ma,LOW);hash(ma+TABLE,1024);
  setup(ma,a,ca,i);memcpy(mb,ma,LOW);memcpy(mb+TABLE,ma+TABLE,1024);memcpy(b,a,sizeof a);b[28]=(uintptr_t)mb;memcpy(cb,ca,160);an=cn=0;
  memcpy(mc,ma,LOW);memcpy(mc+TABLE,ma+TABLE,1024);memcpy(d,a,sizeof d);d[28]=(uintptr_t)mc;memcpy(cd,ca,160);
  t1111_p_cpp_arm_core(d,cd);
  t1111_f_arm_core(a,ca);t1111_f_cpp_arm_core(b,cb);same(a,b,ca,cb);if(memcmp(ma,mb,LOW)||memcmp(ma+TABLE,mb+TABLE,1024))bad("production_memory");same(b,d,cb,cd);if(memcmp(mb,mc,LOW)||memcmp(mb+TABLE,mc+TABLE,1024))bad("prior_cpp_memory");
 }
 printf("DIGEST fnv64=%016llx\n",(unsigned long long)digest);
 unsigned covered=0;for(unsigned i=0;i<110;i++)if(coverage[i])covered++;
 if(lift_cpp_decode_enabled&&(covered!=110||!outputs[0]||!outputs[1]))bad("instruction_or_output_coverage");
 printf("PASS cases=8192 exact_production_cases=8192 instructions=%u/110 outputs=%u/%u alignments=16 overlap_classes=7 state=GPR+RSP+RIP+SIMD+NZCV+context ordered_writes=PASS\n",covered,outputs[0],outputs[1]);fflush(stdout);
 if(argc==4){
  bool aa=!strcmp(argv[3],"aa"),gate=!strcmp(argv[3],"gate");
  // Reset identical input outside each timed interval; each invocation observes
  // identical guest bytes and registers,including when stores overlap inputs.
  cpu_set_t allowed,pinned;CPU_ZERO(&allowed);if(sched_getaffinity(0,sizeof allowed,&allowed))bad("getaffinity");int cpu=-1;for(int j=0;j<CPU_SETSIZE;j++)if(CPU_ISSET(j,&allowed))cpu=j;CPU_ZERO(&pinned);CPU_SET(cpu,&pinned);if(sched_setaffinity(0,sizeof pinned,&pinned))bad("setaffinity");printf("TIMING cpu=%d thread_cpu_clock=1 timer_overhead_included=1\n",cpu);
  const unsigned workloads[]={0,128,768,1234};for(unsigned workload : workloads){
  uint64_t sums[2]={};unsigned rounds=20000;case_id=workload;
  alignas(16)uint64_t init[96];unsigned char ci[160];setup(ma,init,ci,workload);auto*snap=(unsigned char*)malloc(LOW);unsigned char table[1024];memcpy(snap,ma,LOW);memcpy(table,ma+TABLE,1024);
  for(unsigned r=0;r<8;r++){uint64_t elapsed[2]={};for(unsigned k=0;k<rounds;k++)for(unsigned ord=0;ord<2;ord++){
   unsigned v=ord^(r&1);memcpy(ma,snap,LOW);memcpy(ma+TABLE,table,1024);memcpy(a,init,sizeof a);memcpy(ca,ci,160);
   lift_cpp_decode_flags_enabled=(aa||gate)?0:v;auto call=(gate&&!v)?t1111_p_cpp_arm_core:t1111_f_cpp_arm_core;uint64_t start=ns();call(a,ca);elapsed[v]+=ns()-start;sums[v]+=a[19]+a[8]+a[9];
  }
   printf("LOCAL workload=%u round=%u order=%s calls=%u prior_ns=%llu new_ns=%llu ratio=%.6f checksum=%llu/%llu\n",workload,r,r&1?"BA":"AB",rounds,(unsigned long long)elapsed[0],(unsigned long long)elapsed[1],double(elapsed[1])/elapsed[0],(unsigned long long)sums[0],(unsigned long long)sums[1]);fflush(stdout);}
  if(sums[0]!=sums[1])bad("timing_work");free(snap);
  }
 }
 return 0;
}
