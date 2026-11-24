
#include <stdint.h>
#include <stdatomic.h>
#include <pthread.h>
#include <assert.h>
#include <stdio.h>
#include <stddef.h>
#include "gnm_under_test.h"
static _Atomic int done;
static _Atomic uint64_t ack;
static unsigned mode;
static uint64_t clock_value(void){return 0x123456789abcdef0ULL;}
static void *writer(void *unused){
 if(mode==0){for(uint32_t i=1;i<=2000000;i++)put_label(512,2,i,~i);atomic_store(&done,1);return 0;}
 for(uint32_t i=1;i<=200000;i++){
  while(atomic_load_explicit(&ack,memory_order_acquire)!=i-1){}
  *(uint32_t *)(guest+1024)=i;
  if(mode==1)put_label(512,2,i,~i);
  else if(mode==2)put_label(512,1,i,0);
  else {
   uint32_t *packet=(uint32_t *)(guest+128);
   packet[0]=(3u<<30)|(5u<<16)|(IT_WRITE_DATA<<8);
   packet[1]=5u<<8;packet[2]=768;packet[3]=0;
   packet[4]=i;packet[5]=i;packet[6]=0xabcdef00;
   process(128,7,0);
  }
 }
 return 0;
}
static void *reader(void *unused){
 if(mode==0){uint64_t n=0;while(!atomic_load(&done)){uint64_t v=__atomic_load_n((uint64_t *)(guest+512),__ATOMIC_ACQUIRE);if(v){assert((uint32_t)(v>>32)==~(uint32_t)v);n++;}}assert(n);return 0;}
 for(uint32_t i=1;i<=200000;i++){
  if(mode==1){while((uint32_t)__atomic_load_n((uint64_t *)(guest+512),__ATOMIC_ACQUIRE)!=i){};}
  else{uint64_t addr=mode==2?512:772;while(__atomic_load_n((uint32_t *)(guest+addr),__ATOMIC_ACQUIRE)!=i){};}
  assert(*(uint32_t *)(guest+1024)==i);
  if(mode==3)assert(__atomic_load_n((uint32_t *)(guest+768),__ATOMIC_RELAXED)==i);
  atomic_store_explicit(&ack,i,memory_order_release);
 }
 return 0;
}
int main(){
 for(mode=0;mode<4;mode++){
  __atomic_store_n((uint64_t *)(guest+512),0,__ATOMIC_RELAXED);ack=0;done=0;
  pthread_t a,b;assert(!pthread_create(&b,0,reader,0));assert(!pthread_create(&a,0,writer,0));assert(!pthread_join(a,0));assert(!pthread_join(b,0));
 }
 put_label(512,3,0,0);assert(__atomic_load_n((uint64_t *)(guest+512),__ATOMIC_ACQUIRE)==clock_value());
 put_label(512,4,0,0);assert(__atomic_load_n((uint64_t *)(guest+512),__ATOMIC_ACQUIRE)==clock_value());
 uint64_t bad=st_bad;put_label(513,2,1,2);assert(st_bad==bad+1);
 puts("B3 PASS 2M nontearing; 200k MP64 + MP32 + WRITE_DATA middle-flag; clock3/4 + alignment");
}
