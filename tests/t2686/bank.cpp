#include <stdint.h>
#include <stdio.h>
#include <string.h>
extern "C" void run_original(uint64_t*),run_candidate(uint64_t*);
uint64_t coverage[128];
static unsigned char ma[65536],mb[65536],ca[160],cb[160];
static uint64_t a[104],b[104];
static void put(unsigned p,uint64_t v,unsigned n=8){memcpy(ma+p,&v,n);}
int main(){unsigned cases=0;
const uint64_t keys[]={0,1,0xffffffffULL,0x8000000000000000ULL,~0ULL,0x7fffffff80000000ULL};
for(unsigned mode=0;mode<1024;mode++)for(uint64_t key:keys)for(unsigned flags=0;flags<16;flags++)for(unsigned aux=0;aux<4;aux++){
 memset(ma,0,sizeof ma);memset(ca,0x53,sizeof ca);for(unsigned i=0;i<104;i++)a[i]=0x1327456000000000ULL+i*0x1234567ULL;
 // Finite independent roots, chained nodes, inline/external buckets and collisions.
 put(0x828,(mode&1)?0:0x900);put(0x948,(mode&2)?0:0x1000);put(0x858,(mode&4)?0:0x2000);
 for(unsigned node=0;node<4;node++){
  unsigned base=0x1000+node*0x1000,records=0x8000+node*0x100,buckets=0xa000+node*0x100;
  put(base+0x148,(mode&8)?0:2,4);put(base+0x140,(mode&16)?buckets:0);put(base+0x100,records);
  put(base+0x68,(node<2&&(mode&32))?base+0x2000:0);
  unsigned bp=(mode&16)?buckets:base+0x138;put(bp,(mode&64)?0xffffffff:0,4);put(bp+4,(mode&64)?0xffffffff:0,4);
  put(records,(mode&128)?(key^1):key);put(records+8,(mode&256)?0:0xc000+node*8);put(records+16,(mode&512)?1:0xffffffff,4);
  put(records+24,key);put(records+32,0xc100+node*8);put(records+40,0xffffffff,4);
 }
 a[24]=0x800;a[23]=key;a[22]=(mode>>9)&1;a[26]=0xe001;a[27]=0x100;a[28]=(uintptr_t)ma;a[31]=uint64_t(flags)<<28;
 a[96]=(cases&1)?0x400000:0;a[97]=cases&0x1f;ca[0x9c]=aux&1;ca[0x9d]=aux>>1;put(0xe001,0xdead00);put(0x170,(uintptr_t)ca);
 memcpy(mb,ma,sizeof ma);memcpy(cb,ca,sizeof ca);memcpy(b,a,sizeof a);b[28]=(uintptr_t)mb;uint64_t ctx=(uintptr_t)cb;memcpy(mb+0x170,&ctx,8);
 run_original(a);run_candidate(b);
 const unsigned slots[]={8,9,10,11,12,13,14,15,16,19,20,21,22,23,24,25,26,27,29,31};
 for(unsigned k:slots)if(a[k]!=b[k]){printf("FAIL case=%u mode=%u key=%llx flags=%u aux=%u slot=%u a=%llx b=%llx\n",cases,mode,(unsigned long long)key,flags,aux,k,(unsigned long long)a[k],(unsigned long long)b[k]);return 1;}
 memset(ma+0x170,0,8);memset(mb+0x170,0,8);
 if(memcmp(a+32,b+32,66*8)||memcmp(ca,cb,sizeof ca)||memcmp(ma,mb,sizeof ma)){printf("FAIL state/memory case=%u mode=%u\n",cases,mode);return 1;}
 cases++;
}
unsigned reached=0;for(unsigned i=0;i<103;i++)reached+=coverage[i]!=0;
#ifdef T2581_COVERAGE
if(reached!=103){for(unsigned i=0;i<103;i++)if(!coverage[i])printf("missing %u\n",i);return 2;}
#endif
printf("PASS cases=%u coverage=%u/103 GPR RIP RSP SIMD32 FPCR FPSR NZCV PF AF context memory equal\n",cases,reached);
}
