#include "cases.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"CASE_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
T53Case t53_current;
void t53_prepare(const char*id,uint8_t*arena,uint64_t address,T53Case*c){
 guest=arena;memset(c,0,sizeof *c);c->id=id;c->address=address;c->fn=0x1100;
 atomic_store(&t53_callbacks,0);atomic_store(&t53_comparisons,0);atomic_store(&t53_ready,0);atomic_store(&t53_allow,0);atomic_store(&t53_waiter_yields,0);
 if(!strncmp(id,"sort",4)){
  c->sort=1;c->fn=0x1000;c->n=!strcmp(id,"sort-gap")?3:!strcmp(id,"sort-many")||!strcmp(id,"sort-reentrant")||!strcmp(id,"sort-duplicates")?9:2;c->size=!strcmp(id,"sort-wide")?128:16;c->bytes=c->n*c->size;c->reenter=!strcmp(id,"sort-reentrant");
  for(uint64_t i=0;i<c->n;i++){int32_t k=(int32_t)(c->n-i);if(!strcmp(id,"sort-duplicates"))k=(int32_t)(i%3);uint8_t*rec=arena+address+i*c->size;memset(rec,(int)(0x61+i),c->size);memcpy(rec,&k,4);}
  memcpy(c->expected,arena+address,c->bytes);
  /* Independent stable key sort for unique keys; duplicate records are checked
     by key order and permutation, then compared byte-for-byte with the base. */
  for(uint64_t i=0;i<c->n;i++)for(uint64_t j=i+1;j<c->n;j++){int32_t a,b;memcpy(&a,c->expected+i*c->size,4);memcpy(&b,c->expected+j*c->size,4);if(a>b)for(uint64_t k=0;k<c->size;k++){uint8_t v=c->expected[i*c->size+k];c->expected[i*c->size+k]=c->expected[j*c->size+k];c->expected[j*c->size+k]=v;}}
  if(!strcmp(id,"sort-zero")){c->n=0;c->bytes=0;}if(!strcmp(id,"sort-one")){c->n=1;c->bytes=0;}if(!strcmp(id,"sort-size-zero")){c->size=0;c->bytes=0;}if(!strcmp(id,"sort-missing")){c->fn=0;c->bytes=0;}if(!strcmp(id,"sort-invalid")){c->address=0xe0000000ULL-8;c->bytes=0;}if(!strcmp(id,"sort-overflow")){c->n=UINT64_MAX;c->bytes=0;}
 }else{
  c->bytes=8;c->ret=1;memset(arena+address,0,8);c->expected[0]=1;
  if(!strcmp(id,"once-false")||!strcmp(id,"once-clear")||!strcmp(id,"once-retry")){c->pv=1;c->ret=0;c->expected[0]=0;}
  if(!strcmp(id,"once-nonbool"))c->pv=2;
  if(!strcmp(id,"once-low32-zero")){c->pv=3;c->ret=0;c->expected[0]=0;}
  if(!strcmp(id,"once-high"))c->pv=4;
  if(!strcmp(id,"once-reentrant"))c->pv=5;
  if(!strcmp(id,"once-two"))c->pv=6;
  if(!strcmp(id,"once-dma-claim"))c->pv=7;
  if(!strcmp(id,"once-initialized")){arena[address]=0x7f;arena[address+1]=0x6d;c->expected[0]=0x7f;c->expected[1]=0x6d;}
  if(!strcmp(id,"once-missing")){c->fn=0;c->ret=0;c->expected[0]=0;}
  if(!strcmp(id,"once-invalid")){c->address=0xe0000000ULL-4;c->bytes=0;c->ret=0;}
 }
 t53_current=*c;
}
uint64_t t53_execute(T53Case*c){return c->sort?t53_call("qsort",c->address,c->n,c->size,c->fn):t53_call("_ZSt13_Execute_onceRSt9once_flagPFiPvS1_PS1_ES1_",c->address,c->fn,c->pv,0);}
