#include "api.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#define END 0xe0000000ULL
#define CHECK(x) do{if(!(x)){fprintf(stderr,"CASE_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
const char *const t57_names[]={"frexp","frexpf","modf","modff","sincos","sincosf"};
const size_t t57_name_count=sizeof t57_names/sizeof *t57_names;
const char *const t57_modes[]={"finite","negative","one","zero","negative-zero","fraction","subnormal","max","inf","negative-inf","nan",0};
uint8_t *t57_model_guest;static uint8_t model_memory[T57_BYTES];
static uint64_t dbits(double v){uint64_t b;memcpy(&b,&v,8);return b;}
static uint32_t fbits(float v){uint32_t b;memcpy(&b,&v,4);return b;}
static double number(uint64_t b,int f){if(f){uint32_t v=b;float x;memcpy(&x,&v,4);return x;}double x;memcpy(&x,&b,8);return x;}
static int valid(uint64_t a,uint64_t n){return a&&a<END&&n<=END-a;}
static void event(T57Case*c,uint64_t a,uint64_t n){CHECK(c->count<2&&n<=16&&a>=c->begin&&a+n<=c->begin+T57_BYTES);T57Write*w=c->writes+c->count++;w->address=a;w->size=n;memcpy(w->data,c->expected+a-c->begin,n);}
static void check_model(T57Case*c,uint64_t first,uint64_t second,uint64_t input){
 double x=number(input,c->is_f),value=number(c->want.fp_bits,c->is_f);
 if(!c->pair){
  if(!strncmp(c->name,"frexp",5)){
   int32_t got;memcpy(&got,&first,4);int e=0;double want=frexp(x,&e);CHECK(got==e);
   if(isnan(x))CHECK(isnan(value));else CHECK(c->want.fp_bits==(c->is_f?(uint64_t)fbits((float)want):dbits(want)));
  }else{
   double ip;double want=modf(x,&ip);double output=number(first,c->is_f);
   if(isnan(x)){CHECK(isnan(value)&&isnan(output));}
   else{CHECK(output==ip);if(isinf(x))want=0; /* legacy fraction is positive zero for either infinity */
    CHECK(c->want.fp_bits==(c->is_f?(uint64_t)fbits((float)want):dbits(want)));}
  }
 }else{
  CHECK(!c->want.fp_set&&c->want.fp_bits==input);double s=number(first,c->is_f),co=number(second,c->is_f);
  if(isinf(x)||isnan(x)){CHECK(isnan(s)&&isnan(co));}
  else if(fabs(x)<=10){double tolerance=c->is_f?2e-7:1e-13;CHECK(fabs(s-sin(x))<=tolerance&&fabs(co-cos(x))<=tolerance);}
 }
}
void t57_setup(T57Case*c,const char*route,const char*name,const char*mode,const char*layout,uint8_t*g,uint64_t begin){
 memset(c,0,sizeof *c);guest=g;c->name=name;c->route=route;c->begin=begin;c->pair=!strncmp(name,"sincos",6);c->is_f=!strcmp(name,"frexpf")||!strcmp(name,"modff")||!strcmp(name,"sincosf");c->width=!strncmp(name,"frexp",5)||c->is_f?4:8;
 snprintf(c->id,sizeof c->id,"%s:%s:%s",name,mode,layout);
 uint64_t input=c->is_f?fbits(6.5f):dbits(6.5);
 if(!strcmp(mode,"negative"))input=c->is_f?fbits(-6.5f):dbits(-6.5);
 if(!strcmp(mode,"one"))input=c->is_f?fbits(1):dbits(1);
 if(!strcmp(mode,"zero"))input=0;
 if(!strcmp(mode,"negative-zero"))input=c->is_f?0x80000000:0x8000000000000000ULL;
 if(!strcmp(mode,"fraction"))input=c->is_f?fbits(.5f):dbits(.5);
 if(!strcmp(mode,"subnormal"))input=1;
 if(!strcmp(mode,"max"))input=c->is_f?0x7f7fffff:0x7fefffffffffffffULL;
 if(!strcmp(mode,"inf"))input=c->is_f?0x7f800000:0x7ff0000000000000ULL;
 if(!strcmp(mode,"negative-inf"))input=c->is_f?0xff800000:0xfff0000000000000ULL;
 if(!strcmp(mode,"nan"))input=c->is_f?0x7fc00025:0x7ff8000000000025ULL;
 uint64_t a=begin+0xfff,b=begin+0x3ffd,n=c->width;
 if(!strcmp(layout,"same"))b=a;
 if(!strcmp(layout,"forward"))b=a+1;
 if(!strcmp(layout,"backward"))b=a-1;
 if(!strcmp(layout,"tail"))b=a+n-1;
 if(!strcmp(layout,"adjacent"))b=a+n;
 if(!strcmp(layout,"reverse")){uint64_t t=a;a=b;b=t;}
 if(!strcmp(layout,"null-a")||!strcmp(layout,"null-both"))a=0;
 if(!strcmp(layout,"null-b")||!strcmp(layout,"null-both"))b=0;
 if(!strcmp(layout,"invalid-a"))a=END-n+1;
 if(!strcmp(layout,"invalid-b"))b=END-n+1;
 if(!strcmp(layout,"wrap-a"))a=UINT64_MAX;
 if(!strcmp(layout,"wrap-b"))b=UINT64_MAX;
 if(!strcmp(layout,"end")){a=END-n;b=END-n*3;}
 if(!strcmp(layout,"overlap-invalid")){a=END-n;b=a+1;}
 c->args[5]=a;c->args[4]=b;c->args[7]=0x2f000;c->args[22]=input;
 uint64_t reference_args[38]={0};reference_args[5]=0x1000;reference_args[4]=0x2000;reference_args[22]=input;
 memset(model_memory,0x39,sizeof model_memory);t57_model_guest=model_memory;c->want=(LiftHleResult){0,0,input};
 CHECK(t57_model_dispatch_frame(name,reference_args,&c->want.value,T57_BYTES,&c->want)==1);
 uint64_t first=0,second=0;memcpy(&first,model_memory+0x1000,n);memcpy(&second,model_memory+0x2000,n);check_model(c,first,second,input);
 memcpy(c->expected,g+begin,T57_BYTES);
 if(valid(a,n)){CHECK(a>=begin&&a+n<=begin+T57_BYTES);memcpy(c->expected+a-begin,&first,n);}
 if(c->pair&&valid(b,n)){CHECK(b>=begin&&b+n<=begin+T57_BYTES);memcpy(c->expected+b-begin,&second,n);}
 uint64_t low=a<b?a:b,high=a<b?b:a;
 if(c->pair&&valid(a,n)&&valid(b,n)&&high-low<n)event(c,low,high-low+n);
 else{if(valid(a,n))event(c,a,n);if(c->pair&&valid(b,n))event(c,b,n);}
}
extern void host_shim_hit(const void*,uint64_t,LiftHleCall*);
uint64_t t57_execute(T57Case*c){
 c->result=(LiftHleResult){0,0,c->args[22]};
#ifdef __aarch64__
 extern uint64_t t57_trampoline_execute(T57Case*);
 if(!strcmp(c->route,"outer-plt"))return t57_trampoline_execute(c);
#endif
 if(!strcmp(c->route,"outer")){LiftHleCall call={0};memcpy(call.args,c->args,sizeof c->args);call.result=c->result;host_shim_hit((void*)42,t57_site(c->name),&call);c->result=call.result;}
 else if(!strcmp(c->route,"math")){CHECK(me1_math_dispatch_frame(c->name,c->args,&c->result.value,END,&c->result)==1);}
 else c->result.value=hle_dispatch_frame(c->name,c->args,&c->result);
 return c->result.value;
}
