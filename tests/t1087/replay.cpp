#include "model.h"
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <time.h>

extern "C" void cpp_arm_core(uint64_t*,unsigned char*);
struct Range {uint64_t a,n,ok; unsigned char *data;};
struct Snapshot {uint64_t hdr[4],s[96];unsigned char ctx[160];Range ranges[7];};
static Snapshot load(const char *p){FILE*f=fopen(p,"rb");if(!f){perror(p);exit(2);}Snapshot x; if(fread(x.hdr,32,1,f)!=1||fread(x.s,768,1,f)!=1||fread(x.ctx,160,1,f)!=1)exit(3);for(int i=0;i<7;i++){Range r;if(fread(&r.a,24,1,f)!=1||!r.ok||r.n>8192)exit(4);r.data=(unsigned char*)malloc(r.n);if(fread(r.data,r.n,1,f)!=1)exit(5);x.ranges[i]=r;}fclose(f);return x;}
uint64_t coverage[186];
struct Write {uint64_t a,n,v;};static Write arm_writes[65536],cpp_writes[65536];static unsigned arm_count,cpp_count;
extern "C" void trace_arm_write(uint64_t a,unsigned n,uint64_t v){if(arm_count>=65536)exit(12);arm_writes[arm_count++]={a,n,v&((1ull<<(n*8))-1)};}
void trace_cpp_write(uint64_t a,unsigned n,uint64_t v){if(cpp_count>=65536)exit(13);cpp_writes[cpp_count++]={a,n,v&((1ull<<(n*8))-1)};}
[[maybe_unused]] static bool traces_equal(){return arm_count==cpp_count && !memcmp(arm_writes,cpp_writes,arm_count*sizeof(Write));}

static uint64_t reads[8][2],writes[3][2];
void check_read(uint64_t a,unsigned n){for(auto &r:reads)if(a>=r[0] && a+n>=a && a+n<=r[1])return;printf("READ_OUTSIDE_CAPTURE %llx %u\n",(unsigned long long)a,n);exit(10);}
void check_write(uint64_t a,unsigned n){for(auto &r:writes)if(a>=r[0] && a+n>=a && a+n<=r[1])return;printf("WRITE_OUTSIDE_CAPTURE %llx %u\n",(unsigned long long)a,n);exit(11);}

[[maybe_unused]] static uint64_t ns(){timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
int main(int argc,char**argv){if(argc<4)return 2;size_t size=3584ull*1024*1024;auto a=(unsigned char*)mmap(0,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);auto b=(unsigned char*)mmap(0,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);if(a==MAP_FAILED||b==MAP_FAILED)return 3;
 FILE*f=fopen(argv[1],"rb");if(!f)return 4;unsigned char table[0x2000];if(fread(table,sizeof(table),1,f)!=1)return 5;fclose(f);memcpy(a+0x1d3d000,table,sizeof(table));memcpy(b+0x1d3d000,table,sizeof(table));
 unsigned failures=0;uint64_t ta=0,tb=0;unsigned trials=0;
 for(int arg=2;arg+1<argc;arg+=2){auto x=load(argv[arg]),y=load(argv[arg+1]);
 auto setup=[&](unsigned char*m){for(auto&r:x.ranges)memcpy(m+r.a,r.data,r.n);};
 for(int k=0;k<7;k++){reads[k][0]=x.ranges[k].a;reads[k][1]=x.ranges[k].a+x.ranges[k].n;}
 reads[7][0]=0x1d3d000;reads[7][1]=0x1d3f000;
 for(int k=0;k<3;k++){writes[k][0]=x.ranges[k+1].a;writes[k][1]=x.ranges[k+1].a+x.ranges[k+1].n;}
 setup(a);setup(b);alignas(16) uint64_t sa[96],sb[96];unsigned char ca[160],cb[160];memcpy(sa,x.s,768);memcpy(sb,x.s,768);memcpy(ca,x.ctx,160);memcpy(cb,x.ctx,160);sa[28]=(uint64_t)a;sb[28]=(uint64_t)b;
 arm_count=cpp_count=0;arm_core(sa,ca);cpp_arm_core(sb,cb);
#ifdef T1087_COVERAGE
 if(!traces_equal()){printf("WRITE_TRACE mismatch %s\n",argv[arg]);failures++;break;}
#endif
 for(int i=8;i<=26;i++){if(i>=16&&i<=18)continue;if(sa[i]!=sb[i]||sa[i]!=y.s[i]){printf("REG %d sample=%s ARM=%llx CPP=%llx LIVE=%llx\n",i,argv[arg],(unsigned long long)sa[i],(unsigned long long)sb[i],(unsigned long long)y.s[i]);failures++;}}
 if(sa[31]!=sb[31]||sa[31]!=y.s[31]||memcmp(ca+156,cb+156,2)||memcmp(ca+156,y.ctx+156,2)){printf("FLAGS %s NZ=%llx/%llx/%llx PF=%u/%u/%u AF=%u/%u/%u\n",argv[arg],(unsigned long long)sa[31],(unsigned long long)sb[31],(unsigned long long)y.s[31],ca[156],cb[156],y.ctx[156],ca[157],cb[157],y.ctx[157]);failures++;}
 if(memcmp(ca,cb,160)||memcmp(ca,y.ctx,160)){printf("CONTEXT %s\n",argv[arg]);failures++;}
 if(memcmp(sa+32,sb+32,512)||memcmp(sa+32,y.s+32,512)){printf("VECTOR %s\n",argv[arg]);failures++;}
 for(auto&r:y.ranges){if(memcmp(a+r.a,b+r.a,r.n)||memcmp(a+r.a,r.data,r.n)){printf("MEM %s addr=%llx n=%llu\n",argv[arg],(unsigned long long)r.a,(unsigned long long)r.n);failures++;}}
 if(failures)break;

#ifdef T1087_COVERAGE
 uint64_t rng=0x1087abcd;
 for(int seed=0;seed<128;seed++) {
  setup(a);setup(b);memcpy(sa,x.s,768);memcpy(sb,x.s,768);memcpy(ca,x.ctx,160);memcpy(cb,x.ctx,160);sa[28]=(uint64_t)a;sb[28]=(uint64_t)b;
  for(unsigned k=0;k<8192;k++){rng^=rng<<13;rng^=rng>>7;rng^=rng<<17;a[x.ranges[0].a+k]=b[x.ranges[0].a+k]=rng;}
  sa[22]=sb[22]=rng%33;sa[11]=sb[11]=uint32_t(rng>>32);
  arm_count=cpp_count=0;arm_core(sa,ca);cpp_arm_core(sb,cb);
#ifdef T1087_COVERAGE
 if(!traces_equal()){printf("WRITE_TRACE mismatch %s\n",argv[arg]);failures++;break;}
#endif
  bool bad=false;
  for(int k=8;k<=26;k++){if(k>=16&&k<=18)continue;bad|=sa[k]!=sb[k];}
  bad|=sa[31]!=sb[31]||memcmp(ca+156,cb+156,2);
  for(auto&r:x.ranges)bad|=memcmp(a+r.a,b+r.a,r.n)!=0;
  if(bad){printf("FUZZ sample=%s seed=%d\n",argv[arg],seed);failures++;break;}
 }
 if(failures)break;
#endif
 // Verification ends here. Each timed invocation starts from the same registers,
 // context and memory. Snapshot setup and comparison are outside the timed region.
#ifndef T1087_COVERAGE
 for(int rep=0;rep<2000;rep++){setup(a);setup(b);memcpy(sa,x.s,768);memcpy(sb,x.s,768);memcpy(ca,x.ctx,160);memcpy(cb,x.ctx,160);sa[28]=(uint64_t)a;sb[28]=(uint64_t)b;
 uint64_t t;if(rep&1){t=ns();cpp_arm_core(sb,cb);tb+=ns()-t;t=ns();arm_core(sa,ca);ta+=ns()-t;}else{t=ns();arm_core(sa,ca);ta+=ns()-t;t=ns();cpp_arm_core(sb,cb);tb+=ns()-t;}trials++;}
#endif
 }
#ifdef T1087_COVERAGE
 unsigned covered=0;for(unsigned k=0;k<186;k++){if(coverage[k])covered++;else printf("UNCOVERED ordinal=%u\n",k);}printf("COVERAGE %u/186\n",covered);
#endif
 printf("RESULT failures=%u trials=%u arm_ns=%llu cpp_ns=%llu ratio=%.6f\n",failures,trials,(unsigned long long)ta,(unsigned long long)tb,ta?double(tb)/ta:0.);return failures?1:0;}
