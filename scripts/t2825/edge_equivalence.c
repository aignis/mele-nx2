#define _GNU_SOURCE
#define main directed_main
#include "equivalence.c"
#undef main
#include <sys/mman.h>

int main(void) {
 const uint64_t limit=0x80000000ull, page=0x10000;
 uint8_t *arenas[2];
 for(unsigned i=0;i<2;++i){
  arenas[i]=mmap(0,limit+4096,PROT_NONE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);
  if(arenas[i]==MAP_FAILED || mprotect(arenas[i]+limit-page,page,PROT_READ|PROT_WRITE))return 90;
 }
 const struct { const char *name;uint64_t size,dst,src,rcx;int64_t ret; } cases[]={
  {"sceGnmDrawIndexAuto",7,limit-28,3,0,0},
  {"sceGnmDrawIndexAuto",7,limit,3,0,-1},
  {"sceGnmDrawIndexAuto",6,limit-28,3,0,-1},
  {"sceGnmSetVsShader",29,limit-116,limit-64,0,0},
  {"sceGnmSetPsShader350",40,limit-160,limit-64,0,0},
  {"sceGnmDrawIndirect",9,limit-36,3,0,0},
  {"sceGnmInsertPushMarker",6,limit-256,limit-1,0,0},
  {"sceGnmInsertSetMarker",6,limit-256,limit-2,0,0},
  {"sceGnmDrawInitToDefaultContextState400",256,limit-1024,0,0,256}
 };
 for(unsigned k=0;k<sizeof cases/sizeof cases[0];++k){
  uint64_t results[2];int handled[2];
  for(unsigned i=0;i<2;++i){
   guest=arenas[i];memset(guest+limit-page,0xa5,page);memset(guest+limit-64,0,64);
   if(k==7)guest[limit-2]='A';
   uint64_t a[38]={0};a[5]=cases[k].dst;a[4]=cases[k].size;a[3]=cases[k].src;a[2]=cases[k].rcx;a[7]=limit-16;
   results[i]=0x1234;
   handled[i]=i?me1_gnm_packet_dispatch(cases[k].name,a,&results[i]):me1_gnm_dispatch(cases[k].name,a,&results[i]);
  }
  if(handled[0]!=1 || handled[1]!=1 || results[0]!=(uint64_t)cases[k].ret || results[0]!=results[1] ||
     memcmp(arenas[0]+limit-page,arenas[1]+limit-page,page)){
   fprintf(stderr,"EDGE_FAIL case=%u name=%s ret=%llx/%llx\n",k,cases[k].name,(unsigned long long)results[0],(unsigned long long)results[1]);return 1;
  }
  printf("PASS edge=%u %s protected-next-page return-and-PM4\n",k,cases[k].name);
 }
 return 0;
}
