#include "api.h"
#include "hle_call.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#define END 0xe0000000ULL
#define CHECK(x) do{if(!(x)){fprintf(stderr,"CASE_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
const char *const t55_ids[]={
 "strcpy-text","strcpy-empty","strcpy-invalid","strcpy-end",
 "strncpy-pad","strncpy-truncate","strncpy-zero","strncpy-invalid",
 "strcat-text","strcat-empty","strcat-invalid",
 "strlcpy-text","strlcpy-truncate","strlcpy-one","strlcpy-empty","strlcpy-zero","strlcpy-invalid",
 "wcscpy-text","wcscpy-empty","wcscpy-end","wcscpy-source-end","wcscpy-invalid",
 "wcsncpy-pad","wcsncpy-truncate","wcsncpy-zero","wcsncpy-end","wcsncpy-invalid","wcsncpy-overflow",
 "wcscat-text","wcscat-empty","wcscat-full","wcscat-end","wcscat-invalid",
 "strtok_r-sequence","strtok_r-save","strtok_r-nodelim","strtok_r-empty","strtok_r-delimiters","strtok_r-invalid","strtok_r-invalid-input","strtok_r-null","strtok_r-alias",
 "wcstok-sequence","wcstok-save","wcstok-nodelim","wcstok-empty","wcstok-delimiters","wcstok-invalid","wcstok-invalid-input","wcstok-null","wcstok-alias"};
const size_t t55_id_count=sizeof t55_ids/sizeof *t55_ids;
static void text(uint8_t *g,uint64_t a,const char*s,int wide){for(size_t i=0;;i++){if(wide){uint16_t v=s[i]?(uint16_t)(0x100+(unsigned char)s[i]):0;memcpy(g+a+i*2,&v,2);}else g[a+i]=s[i];if(!s[i])break;}}
static void event(T55Case*c,T55Step*s,uint8_t*model,uint64_t a,const void*data,size_t n){CHECK(s->count<2&&n<=256&&a>=c->begin&&a+n<=c->begin+T55_BYTES);T55Write*w=s->writes+s->count++;w->address=a;w->size=n;memcpy(w->data,data,n);memcpy(model+a-c->begin,data,n);}
void t55_setup(T55Case*c,const char*route,const char*id,uint8_t*g,uint64_t begin){
 memset(c,0,sizeof *c);c->id=id;c->route=route;c->begin=begin;guest=g;
 static const char*names[]={"strcpy","strncpy","strcat","strlcpy","wcscpy","wcsncpy","wcscat","strtok_r","wcstok"};
 for(size_t i=0;i<9;i++)if(!strncmp(id,names[i],strlen(names[i]))&&id[strlen(names[i])]=='-')c->name=names[i];CHECK(c->name);
 const char*mode=id+strlen(c->name)+1;int wide=c->name[0]=='w',unit=wide?2:1,tok=strstr(c->name,"tok")!=0;
 uint64_t dst=begin+0xfff,src=0x22000,save=begin+0x2ffd;uint8_t model[T55_BYTES];
 if(!strcmp(mode,"end")||!strcmp(mode,"source-end")||!strcmp(mode,"full"))dst=END-8;
 text(g,src,!wide&&!strcmp(mode,"end")?"ABCDEFGHIJK":"ABCDE",wide);
 if(tok){
  const char*input=!strcmp(mode,"empty")?"":!strcmp(mode,"delimiters")?",,,":!strcmp(mode,"nodelim")?"alpha":"::alpha,beta:gamma";
  text(g,dst,input,wide);text(g,src,",:",wide);
  uint64_t init=!strcmp(mode,"null")?0:dst;memcpy(g+save,&init,8);
  if(!strcmp(mode,"alias"))save=dst; /* cursor aliases the token, keeping store order visible */
 }else if(strstr(c->name,"cat"))text(g,dst,"pre",wide);
 else memset(g+dst,0x5a,8);
 if(!strcmp(mode,"source-end")){src=END-2;uint16_t v=0x142;memcpy(g+src,&v,2);}
 if(!strcmp(mode,"full"))memset(g+dst,0x41,8);
 memcpy(c->initial,g+begin,T55_BYTES);memcpy(model,c->initial,T55_BYTES);
 c->count=tok&&!strcmp(mode,"sequence")?5:1;

 for(unsigned k=0;k<c->count;k++){
  T55Step*s=c->steps+k;s->args[5]=dst;s->args[4]=src;s->args[3]=0xdeadbeef;s->args[7]=0x2f000;
  if(tok){
   if(k||!strcmp(mode,"save")||!strcmp(mode,"null"))s->args[5]=0;
   s->args[3]=save;
   if(!strcmp(mode,"invalid"))s->args[3]=END-4;
   if(!strcmp(mode,"invalid-input"))s->args[4]=END;
   if(!strcmp(mode,"invalid")||!strcmp(mode,"invalid-input")||!strcmp(mode,"null")){s->ret=0;}
   else {
    /* Known tokens give an independent oracle, with a changed delimiter on the
       third call. Bytes beyond every write stay from the initial image. */
    unsigned start=0,stop=0,next=0;int cut=0;
    if(!strcmp(mode,"empty")){start=stop=next=0;}
    else if(!strcmp(mode,"delimiters")){start=stop=next=3;}
    else if(!strcmp(mode,"nodelim")){start=0;stop=next=5;}
    else if(k==0){start=2;stop=7;next=8;cut=1;}
    else if(k==1){start=8;stop=12;next=13;cut=1;}
    else {start=13;stop=next=18; if(k==2){s->args[4]=0x23000;text(g,0x23000,";",wide);} }

    if(k>=3||!strcmp(mode,"empty")||!strcmp(mode,"delimiters"))s->ret=0;
    else s->ret=dst+start*unit;
    if(cut){uint16_t zero=0;event(c,s,model,dst+stop*unit,&zero,unit);}
    uint64_t val=dst+next*unit;event(c,s,model,save,&val,8);
   }
  }else{
   int copy=!strcmp(c->name,"strcpy")||!strcmp(c->name,"wcscpy");
   int ncopy=!strcmp(c->name,"strncpy")||!strcmp(c->name,"wcsncpy");
   int cat=strstr(c->name,"cat")!=0;
   int lcopy=!strcmp(c->name,"strlcpy");
   uint64_t n=(!strcmp(mode,"empty")?0:!wide&&!strcmp(mode,"end")?11:5),count=!strcmp(mode,"truncate")?3:!strcmp(mode,"zero")?0:!strcmp(mode,"one")?1:8;
   if(!strcmp(mode,"empty"))text(g,src,"",wide);
   s->args[3]=copy?0:count; /* RDX must not bound strcpy/wcscpy */
   s->ret=lcopy?n:dst;
   if(!strcmp(mode,"invalid")||!strcmp(mode,"overflow")){s->args[5]=!strcmp(mode,"overflow")?dst:END;s->args[3]=!strcmp(mode,"overflow")?UINT64_MAX:s->args[3];s->ret=cat?s->args[5]:lcopy?n:0;}
   else{
    uint64_t a=dst+(cat?3*unit:0),bytes=0;uint8_t out[256]={0};
    if(copy)bytes=(n+1)*unit;
    if(ncopy)bytes=count*unit;
    if(lcopy)bytes=count?((n<count-1?n:count-1)+1):0;
    if(cat)bytes=(n+1)*unit;
    if(!strcmp(mode,"end")){if(copy)bytes=wide?8:8;if(ncopy){s->args[3]=4;bytes=8;}if(cat)bytes=2;}
    if(!strcmp(mode,"source-end")){bytes=4;}
    if(!strcmp(mode,"full"))bytes=0;
    for(uint64_t i=0;i<bytes/unit;i++){uint16_t ch=i<n?(wide?0x100+'A'+i:'A'+i):0;
     if(lcopy&&i==bytes-1)ch=0;
     if(wide)memcpy(out+i*2,&ch,2);else out[i]=(uint8_t)ch;
    }
    if(!strcmp(mode,"end")&&copy&&wide)memset(out+6,0,2);
    if(!strcmp(mode,"source-end")){memcpy(out,g+src,2);memset(out+2,0,2);}
    if(!strcmp(mode,"end")&&cat){uint16_t ch=0x141;memcpy(out,&ch,2);}
    if(bytes){if(a>=begin&&a+bytes<=begin+T55_BYTES)event(c,s,model,a,out,bytes);else{ /* Boundary bank remaps begin near END. */ CHECK(0);}}
   }
  }
  memcpy(s->after,model,T55_BYTES);
 }
 /* Include source setup changes in initial state; source is outside checked window. */
}
extern void host_shim_hit(const void*,uint64_t,LiftHleCall*);
uint64_t t55_execute(T55Case*c){T55Step*s=c->steps+c->index;
#ifdef __aarch64__
 extern uint64_t t55_trampoline_execute(T55Case*);
 if(!strcmp(c->route,"outer-plt"))return t55_trampoline_execute(c);
#endif
 if(!strcmp(c->route,"outer")){LiftHleCall call={0};memcpy(call.args,s->args,sizeof s->args);host_shim_hit((void*)42,t55_site(c->name),&call);return call.result.value;}
 return hle_dispatch(c->name,s->args);
}
