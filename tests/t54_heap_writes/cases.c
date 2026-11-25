#include "api.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define CHECK(x) do{if(!(x)){fprintf(stderr,"CASE_FAIL %d %s\n",__LINE__,#x);exit(19);}}while(0)
#define MSP "sceLibcMspace"
uint64_t t54_call(T54Case*c,int model,const char*name,uint64_t x,uint64_t y,uint64_t z,uint64_t w){
 uint64_t a[40]={0},r;a[5]=x;a[4]=y;a[3]=z;a[2]=w;a[7]=0x2f000;
 if(model)CHECK(t54_model_guest==c->mem);else CHECK(guest==c->mem);
 if(c->provider==2)return model?t54_model_hle_dispatch(name,a):hle_dispatch(name,a);
 if(c->provider==1){
  uint64_t (*fn)(uint8_t*,uint64_t,uint64_t,uint64_t)=0;
  if(!strcmp(name,"malloc"))fn=model?t54_model_fast_malloc:lift_fast_heap_malloc;
  if(!strcmp(name,"calloc"))fn=model?t54_model_fast_calloc:lift_fast_heap_calloc;
  if(!strcmp(name,"realloc"))fn=model?t54_model_fast_realloc:lift_fast_heap_realloc;
  if(!strcmp(name,"free"))fn=model?t54_model_fast_free:lift_fast_heap_free;
  if(fn){r=fn(c->mem,x,y,z);if(r!=UINT64_MAX)return r;}
 }
 CHECK(model?t54_model_dispatch(name,a,&r):lift_heap_dispatch(name,a,&r));return r;
}
static uint64_t alloc(T54Case*c,int model,uint64_t n){uint64_t p=t54_call(c,model,"malloc",n,0,0,0);CHECK(p);return p;}
void t54_setup(T54Case*c,int provider,uint8_t*mem,const char*id,uint64_t out){
 *c=(T54Case){.provider=provider,.mem=mem,.id=id,.out=out};int model=mem==t54_model_guest;
 /* First fast allocation falls through exactly as the production trampoline. */
 alloc(c,model,32);
 if(!strcmp(id,"free-links")){uint64_t p=alloc(c,model,64);alloc(c,model,64);c->p=alloc(c,model,64);alloc(c,model,64);t54_call(c,model,"free",p,0,0,0);}
 else if(!strcmp(id,"reuse")){c->p=alloc(c,model,256);alloc(c,model,16);uint64_t small=alloc(c,model,16);alloc(c,model,16);uint64_t tail=alloc(c,model,16);alloc(c,model,16);t54_call(c,model,"free",c->p,0,0,0);t54_call(c,model,"free",tail,0,0,0);t54_call(c,model,"free",small,0,0,0);}
 else if(!strncmp(id,"realloc",7)||!strncmp(id,"aligned",7)){
  c->p=!strncmp(id,"aligned",7)?t54_call(c,model,"memalign",256,64,0,0):alloc(c,model,!strcmp(id,"realloc-shrink")?256:64);CHECK(c->p);memset(mem+c->p,0x5a,!strcmp(id,"realloc-shrink")?256:64);
  if(!strcmp(id,"realloc-move")||!strncmp(id,"aligned",7))c->guard=alloc(c,model,32);
 }
 memset(mem+out,0xa5,32);
}
uint64_t t54_step(T54Case*c,int model){
 const char*id=c->id;
 if(!strcmp(id,"malloc"))c->result=t54_call(c,model,"malloc",96,0,0,0);
 else if(!strcmp(id,"malloc-zero"))c->result=t54_call(c,model,"malloc",0,0,0,0);
 else if(!strcmp(id,"free-links"))c->result=t54_call(c,model,"free",c->p,0,0,0);
 else if(!strcmp(id,"reuse"))c->result=t54_call(c,model,"malloc",128,0,0,0);
 else if(!strcmp(id,"calloc"))c->result=t54_call(c,model,"calloc",7,13,0,0);
 else if(!strcmp(id,"calloc-zero"))c->result=t54_call(c,model,"calloc",0,4,0,0);
 else if(!strcmp(id,"calloc-overflow"))c->result=t54_call(c,model,"calloc",UINT64_MAX,2,0,0);
 else if(!strcmp(id,"zero-env"))c->result=t54_call(c,model,"malloc",91,0,0,0);
 else if(!strcmp(id,"realloc-move"))c->result=t54_call(c,model,"realloc",c->p,8192,0,0);
 else if(!strcmp(id,"realloc-grow"))c->result=t54_call(c,model,"realloc",c->p,512,0,0);
 else if(!strcmp(id,"realloc-shrink"))c->result=t54_call(c,model,"realloc",c->p,32,0,0);
 else if(!strcmp(id,"realloc-zero"))c->result=t54_call(c,model,"realloc",c->p,0,0,0);
 else if(!strcmp(id,"realloc-oom"))c->result=t54_call(c,model,"realloc",c->p,0x40000000ULL,0,0);
 else if(!strcmp(id,"realloc-overflow"))c->result=t54_call(c,model,"realloc",c->p,UINT64_MAX,0,0);
 else if(!strcmp(id,"align"))c->result=t54_call(c,model,"memalign",1024,96,0,0);
 else if(!strcmp(id,"align-bad"))c->result=t54_call(c,model,"aligned_alloc",3,96,0,0);
 else if(!strcmp(id,"aligned-move"))c->result=t54_call(c,model,MSP "Reallocalign",0x4d535031,c->p,512,1024);
 else if(!strcmp(id,"aligned-oom"))c->result=t54_call(c,model,MSP "Reallocalign",0x4d535031,c->p,0x40000000ULL,1024);
 else if(!strcmp(id,"posix"))c->result=t54_call(c,model,MSP "PosixMemalign",0x4d535031,c->out,256,91);
 else if(!strcmp(id,"posix-oom"))c->result=t54_call(c,model,MSP "PosixMemalign",0x4d535031,c->out,256,0x40000000ULL);
 else if(!strcmp(id,"bad-free"))c->result=t54_call(c,model,"free",0x1234,0,0,0);
 else if(!strcmp(id,"bad-realloc"))c->result=t54_call(c,model,"realloc",0x1234,64,0,0);
 else if(!strcmp(id,"posix-wrap"))c->result=t54_call(c,model,MSP "PosixMemalign",0x4d535031,UINT64_MAX,256,91);
 else if(!strcmp(id,"stats")){uint64_t a[40]={0};a[5]=0x4d535031;a[4]=c->out;a[7]=0x2f000;c->result=model?t54_model_hle_dispatch(MSP "MallocStats",a):hle_dispatch(MSP "MallocStats",a);}
 else CHECK(0);
 return c->result;
}
void t54_verify(T54Case*c,int model){
 const char*id=c->id;uint64_t r=c->result;
 if(!strcmp(id,"free-links")||!strcmp(id,"bad-free")||!strcmp(id,"bad-realloc")){CHECK(!r);return;}
 if(!strcmp(id,"posix-wrap")){CHECK(!r);for(unsigned i=0;i<32;i++)CHECK(c->mem[c->out+i]==0xa5);return;}
 if(!strcmp(id,"realloc-oom")||!strcmp(id,"realloc-overflow")||!strcmp(id,"aligned-oom")){CHECK(!r);for(unsigned i=0;i<64;i++)CHECK(c->mem[c->p+i]==0x5a);uint64_t p=c->p;
  if(c->provider!=2)CHECK(t54_call(c,model,MSP "MallocUsableSize",0x4d535031,p,0,0)>=64);
  t54_call(c,model,"free",p,0,0,0);uint64_t fresh=t54_call(c,model,"malloc",64,0,0,0);CHECK(fresh);if(c->provider==2)CHECK(fresh==p);return;}
 if(!strcmp(id,"calloc-overflow")){CHECK(!r);return;}
 if(!strcmp(id,"posix-oom")){uint64_t p;memcpy(&p,c->mem+c->out,8);CHECK(r==12&&!p);return;}
 if(!strcmp(id,"posix")){uint64_t p;memcpy(&p,c->mem+c->out,8);CHECK(!r&&p&&!(p&255));return;}
 if(!strcmp(id,"stats")){CHECK(!r);for(unsigned i=0;i<32;i++)CHECK(!c->mem[c->out+i]);return;}
 CHECK(r&&!(r&15));
 if(!strcmp(id,"align")||!strcmp(id,"aligned-move"))CHECK(!(r&1023));
 if(!strcmp(id,"aligned-move")||!strcmp(id,"realloc-move")||!strcmp(id,"realloc-grow")||!strcmp(id,"realloc-zero"))for(unsigned i=0;i<64;i++)CHECK(c->mem[r+i]==0x5a);
 if(!strcmp(id,"realloc-shrink"))for(unsigned i=0;i<32;i++)CHECK(c->mem[r+i]==0x5a);
 if(!strcmp(id,"calloc")||!strcmp(id,"zero-env"))for(unsigned i=0;i<91;i++)CHECK(!c->mem[r+i]);
 if(!strcmp(id,"calloc-zero")&&c->provider!=2)CHECK(!c->mem[r]);
}
