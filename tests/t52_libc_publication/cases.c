#include "cases.h"
#include "hle_call.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#define LIMIT 0xe0000000ULL
#define CHECK(x) do{if(!(x)){fprintf(stderr,"CASE_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
const char *const t52_ids[]={
"memcpy-1","memcpy-64","memcpy-large","memcpy-zero","memcpy-zero-upper","memcpy-zero-end","memcpy-invalid-dst","memcpy-invalid-src","memcpy-overflow","memcpy-length-overflow","memcpy-forward","memcpy-backward",
"memmove-1","memmove-64","memmove-large","memmove-zero","memmove-zero-upper","memmove-zero-end","memmove-invalid-dst","memmove-invalid-src","memmove-overflow","memmove-length-overflow","memmove-forward","memmove-backward","memmove-self",
"memset-1","memset-64","memset-large","memset-zero","memset-zero-upper","memset-zero-end","memset-invalid-dst","memset-overflow","memset-length-overflow"};
const size_t t52_id_count=sizeof(t52_ids)/sizeof(t52_ids[0]);
void t52_prepare(const char *route,const char *id,uint8_t *arena,uint64_t address,T52Case*c){
 guest=arena;memset(c,0,sizeof *c);c->id=id;c->route=route;c->name=!strncmp(id,"memcpy-",7)?"memcpy":!strncmp(id,"memmove-",8)?"memmove":"memset";
 const char*mode=id+strlen(c->name)+1;int set=!strcmp(c->name,"memset");
 c->dst=address;c->src=set?0x1a5:0x22000;c->n=!strcmp(mode,"1")?1:!strcmp(mode,"large")?8190:64;
 if(!strcmp(mode,"forward")){c->src=c->dst+1;c->n=48;c->overlap=1;}
 if(!strcmp(mode,"backward")){c->src=c->dst-7;c->n=48;c->overlap=1;}
 if(!strcmp(mode,"self")){c->src=c->dst;c->n=48;c->overlap=1;}
 if(!strcmp(mode,"zero"))c->n=0;
 if(!strcmp(mode,"zero-upper")){c->dst=LIMIT-1;if(!set)c->src=LIMIT-1;c->n=0;}
 if(!strcmp(mode,"zero-end")){c->dst=LIMIT;c->n=0;}
 if(!strcmp(mode,"invalid-dst")){c->dst=LIMIT-2;c->n=4;}
 if(!strcmp(mode,"invalid-src")){c->src=LIMIT-2;c->n=4;}
 if(!strcmp(mode,"overflow"))c->dst=UINT64_MAX;
 if(!strcmp(mode,"length-overflow"))c->n=UINT64_MAX;
 c->valid=c->dst<LIMIT&&c->n<=LIMIT-c->dst&&(set||(c->src<LIMIT&&c->n<=LIMIT-c->src));c->size=c->valid?c->n:0;c->ret=c->valid?c->dst:0;
 if(c->valid&&c->n){
  CHECK(c->size<=sizeof c->expected);
  if(!set)for(size_t i=0;i<c->size;i++)arena[c->src+i]=(uint8_t)('a'+(i/4)%20);
  for(size_t i=0;i<c->size;i++)c->expected[i]=set?0xa5:(uint8_t)('a'+(i/4)%20);
  /* The bare memcpy is a forward loop even for overlapping inputs. Its
     established extension differs from the memmove used by the other paths. */
  if(!strcmp(route,"bare")&&!strcmp(c->name,"memcpy")&&c->src<c->dst&&c->dst-c->src<c->n)
   for(size_t i=c->dst-c->src;i<c->size;i++)c->expected[i]=c->expected[i-(c->dst-c->src)];
 }
}
extern uint64_t lift_fast_memcpy(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_memmove(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_memset(uint8_t*,uint64_t,uint64_t,uint64_t);
extern void host_shim_hit(const void*,uint64_t,LiftHleCall*);
uint64_t t52_execute(T52Case*c){
#ifdef __aarch64__
 extern uint64_t t52_trampoline_execute(T52Case*);
 if(strstr(c->route,"-plt"))return t52_trampoline_execute(c);
#endif
 if(!strcmp(c->route,"fast")){if(!strcmp(c->name,"memcpy"))return lift_fast_memcpy(guest,c->dst,c->src,c->n);if(!strcmp(c->name,"memmove"))return lift_fast_memmove(guest,c->dst,c->src,c->n);return lift_fast_memset(guest,c->dst,c->src,c->n);}
 LiftHleCall call={0};call.args[7]=0x2f000;call.args[5]=c->dst;call.args[4]=c->src;call.args[3]=c->n;
 if(!strcmp(c->route,"outer")){uint64_t site=!strcmp(c->name,"memcpy")?0x1000:!strcmp(c->name,"memmove")?0x1010:0x1020;host_shim_hit((void*)42,site,&call);return call.result.value;}
 return hle_dispatch(c->name,call.args);
}
