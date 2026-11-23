/* Host-only contract validator; never linked in console builds. */
#include "lift_videocore_abi.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static size_t arena_size;
static unsigned active,busy,submits,presents,invalidates,max_pairs,violations;
unsigned long long lift_vc_mock_filtered;
static uint64_t last_present_flip;
extern uint64_t lift_render_flips(void);
static void bad(const char *s){++violations;fprintf(stderr,"VC_MOCK_VIOLATION %s\n",s);}
int lift_vc_init(void *w,uint32_t x,uint32_t y,void *g,size_t size){(void)w;if(active||!x||!y||!g||!size){bad("init");return -1;}arena_size=size;active=1;return 0;}
int lift_vc_register_buffers(uint32_t start,uint32_t count,const uint64_t *a,const LiftVcBufferAttr *b){
 if(!active||!a||!b||start>16||count>16-start){bad("register");return -1;}
 for(uint32_t i=0;i<count;i++)if(a[i]>=arena_size){bad("register_range");return -1;} return 0;
}
int lift_vc_submit_gfx(const LiftVcSpan *d,uint32_t nd,const LiftVcSpan *c,uint32_t nc){
 if(!active||busy||nd!=nc||(nd&&(!d||!c))){bad("submit_state");return -1;}busy=1;
 for(uint32_t i=0;i<nd;i++){
  if(!d[i].guest_addr||!d[i].words||!d[i].dwords||d[i].dwords>0xfffff||d[i].guest_addr>=arena_size||(uint64_t)d[i].dwords*4>arena_size-d[i].guest_addr){bad("dcb");busy=0;return -1;}
  if((!c[i].dwords&&(c[i].guest_addr||c[i].words))||(c[i].dwords&&(!c[i].guest_addr||!c[i].words||c[i].guest_addr>=arena_size||(uint64_t)c[i].dwords*4>arena_size-c[i].guest_addr))){bad("ccb");busy=0;return -1;}
 }
 submits++;if(nd>max_pairs)max_pairs=nd;busy=0;return 0; /* no asynchronous work: drain complete */
}
int lift_vc_present(uint32_t index,uint64_t arg){(void)arg;uint64_t flip=lift_render_flips();if(!active||busy||index>=16||flip<=last_present_flip){bad("present");return -1;}last_present_flip=flip;presents++;return 0;}
void lift_vc_invalidate_memory(uint64_t a,size_t n){if(!active||busy||!n||a<0x40000000ull||a>=arena_size||n>arena_size-a){bad("invalidate");return;}invalidates++;if(getenv("ME1_VC_DISPATCH_TEST"))printf("VC_MOCK_INVALIDATE %llx %zu\n",(unsigned long long)a,n);}
void lift_vc_shutdown(void){if(!active||busy)bad("shutdown");active=0;printf("VC_MOCK_FILTERED %llu\n",lift_vc_mock_filtered);printf("VC_MOCK_SUMMARY submits=%u presents=%u invalidates=%u max_pairs=%u violations=%u\n",submits,presents,invalidates,max_pairs,violations);fflush(stdout);}
