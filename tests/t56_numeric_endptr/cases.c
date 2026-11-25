#include "api.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#define END 0xe0000000ULL
#define CHECK(x) do{if(!(x)){fprintf(stderr,"CASE_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
const char *const t56_names[]={"strtol","strtoll","strtoull","_Stoul","_Stoull","_WStoul","strtod","wcstod","strtof","atof"};
const size_t t56_name_count=sizeof t56_names/sizeof *t56_names;
const char *const t56_integer_modes[]={"valid","partial","empty","whitespace","nodigits","sign","hex","octal","binary","prefix","trailing","max","overflow","neg-overflow","i64-bound","base36","base1",0};
const char *const t56_float_modes[]={"valid","partial","empty","whitespace","nodigits","sign","trailing","exponent-partial","fraction","fraction-empty","overflow","underflow","signedzero","unsupported-inf","hex","rounding",0};
static uint64_t double_bits(double v){uint64_t b;memcpy(&b,&v,8);return b;}
static uint64_t float_bits(float v){uint32_t b;memcpy(&b,&v,4);return b;}
void t56_setup(T56Case*c,const char*route,const char*name,const char*mode,const char*layout,uint8_t*g,uint64_t begin){
 memset(c,0,sizeof *c);guest=g;c->name=name;c->route=route;c->begin=begin;c->floating=!strcmp(name,"strtod")||!strcmp(name,"wcstod")||!strcmp(name,"strtof")||!strcmp(name,"atof");c->wide=!strcmp(name,"wcstod")||!strcmp(name,"_WStoul");
 snprintf(c->id,sizeof c->id,"%s:%s:%s",name,mode,layout);c->src=0x22000;c->dst=begin+0xfff;
 const char*text=0;uint64_t n=0,v=0,base=10;double f=0;
#define MODE(m,s,k,integer,real) if(!strcmp(mode,m)){text=s;n=k;v=(uint64_t)(integer);f=real;}
 if(!c->floating){
  MODE("valid","12345",5,12345,0) MODE("partial"," -42tail",4,-42,0) MODE("empty","",0,0,0)
  MODE("whitespace"," \t",0,0,0) MODE("nodigits","xyz",0,0,0) MODE("sign","+",0,0,0)
  MODE("hex","0x2aZ",4,42,0) MODE("octal","0779",3,63,0) MODE("binary","10102",4,10,0)
  MODE("prefix","0x",0,0,0) MODE("trailing","-17 22",3,-17,0)
  MODE("max","18446744073709551615!",20,UINT64_MAX,0) MODE("overflow","18446744073709551616!",20,0,0)
  MODE("neg-overflow","-18446744073709551617!",21,UINT64_MAX,0)
  MODE("i64-bound","-9223372036854775808x",20,0x8000000000000000ULL,0)
  MODE("base36","zZ!",2,1295,0) MODE("base1","10",0,0,0)
  if(!strcmp(mode,"hex")||!strcmp(mode,"octal")||!strcmp(mode,"prefix"))base=0;
  if(!strcmp(mode,"binary"))base=2;if(!strcmp(mode,"base36"))base=36;if(!strcmp(mode,"base1"))base=1;
 }else{
  MODE("valid","12.5",4,0,12.5) MODE("partial","  -12.5e2xyz",9,0,-1250)
  MODE("empty","",0,0,0) MODE("whitespace"," \t",0,0,0) MODE("nodigits","xyz",0,0,0) MODE("sign","+",0,0,0)
  MODE("trailing","1.25xyz",4,0,1.25) MODE("exponent-partial","1.25e+",4,0,1.25)
  MODE("fraction",".5x",2,0,.5) MODE("fraction-empty",".",0,0,0)
  MODE("overflow","1e10000x",7,0,0) MODE("underflow","-1e-10000x",9,0,-0.)
  MODE("signedzero","-0",2,0,-0.) MODE("unsupported-inf","inf",0,0,0)
  MODE("hex","0x10",1,0,0) MODE("rounding","16777217",8,0,16777217.)
 }
#undef MODE
 CHECK(text);
 if(!strcmp(layout,"null"))c->dst=0;
 if(!strcmp(layout,"end"))c->dst=END-8;
 if(!strcmp(layout,"invalid"))c->dst=END-4;
 if(!strcmp(layout,"wrap"))c->dst=UINT64_MAX;
 if(!strcmp(layout,"alias"))c->src=c->dst;
 if(!strcmp(layout,"source-end")){c->src=END-2;text=c->wide?"7":"76";n=c->wide?1:2;v=c->wide?7:76;f=(double)v;}
 size_t length=strlen(text);
 for(size_t i=0;i<=length;i++){
  uint64_t a=c->src+i*(c->wide?2:1);if(a+(c->wide?2:1)>END)break;
  if(c->wide){uint16_t ch=(uint8_t)text[i];memcpy(g+a,&ch,2);}else g[a]=(uint8_t)text[i];
 }
 c->end=c->src+n*(c->wide?2:1);c->args[5]=c->src;c->args[4]=c->dst;c->args[3]=base;c->args[7]=0x2f000;
 c->want.value=c->floating?0:v;c->want.fp_set=c->floating?1:0;c->want.fp_bits=c->floating?(!strcmp(name,"strtof")?float_bits((float)f):double_bits(f)):0x123456789abcdef0ULL;
 if(!strcmp(mode,"overflow")&&c->floating)c->want.fp_bits=!strcmp(name,"strtof")?0x7f800000:0x7ff0000000000000ULL;
 memcpy(c->expected,g+begin,T56_BYTES);
 if(strcmp(name,"atof")&&c->dst&&c->dst<END&&8<=END-c->dst){c->size=8;CHECK(c->dst>=begin&&c->dst+8<=begin+T56_BYTES);memcpy(c->expected+c->dst-begin,&c->end,8);}
}
extern void host_shim_hit(const void*,uint64_t,LiftHleCall*);
uint64_t t56_execute(T56Case*c){
 c->result=(LiftHleResult){0,0,0x123456789abcdef0ULL};
#ifdef __aarch64__
 extern uint64_t t56_trampoline_execute(T56Case*);
 if(!strcmp(c->route,"outer-plt"))return t56_trampoline_execute(c);
#endif
 if(!strcmp(c->route,"outer")){LiftHleCall call={0};memcpy(call.args,c->args,sizeof c->args);call.result=c->result;host_shim_hit((void*)42,t56_site(c->name),&call);c->result=call.result;}
 else if(!strcmp(c->route,"math")){CHECK(c->floating);CHECK(me1_math_dispatch_frame(c->name,c->args,&c->result.value,END,&c->result)==1);}
 else c->result.value=hle_dispatch_frame(c->name,c->args,&c->result);
 return c->result.value;
}
