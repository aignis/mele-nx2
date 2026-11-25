#include "api.h"
#include <string.h>
#include <stdio.h>
#include <stdlib.h>
#define END 0xe0000000ULL
#define CHECK(x) do{if(!(x)){fprintf(stderr,"CASE_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
uint8_t*t58_model_guest;int t58_model_running;static T58Case*record;
const char*const t58_names[]={"vsnwprintf_s","vswprintf","vswprintf_s","swprintf","swprintf_s","vsnprintf","vsprintf","vsnprintf_s","sprintf","snprintf","sprintf_s","printf","fprintf","wprintf"};
const size_t t58_name_count=sizeof t58_names/sizeof *t58_names;
static void put(uint8_t*g,uint64_t at,uint64_t v,unsigned n){memcpy(g+at,&v,n);}
static void text(uint8_t*g,uint64_t at,const char*s,int wide){for(size_t i=0;;i++){put(g,at+i*(wide?2:1),(uint8_t)s[i],wide?2:1);if(!s[i])break;}}
void t58_model_note(uint64_t a,uint64_t n){CHECK(record&&t58_model_running&&a>=record->begin&&a+n<=record->begin+T58_BYTES);unsigned order=++record->serial;for(uint64_t i=0;i<n;i++){unsigned at=(unsigned)(a-record->begin+i);if(!record->mask[at])record->order[at]=order;record->mask[at]=1;}}
void t58_setup(T58Case*c,const char*route,const char*name,const char*mode,uint8_t*g){
 memset(c,0,sizeof*c);guest=g;c->name=name;c->route=route;c->begin=T58_BEGIN;c->is_va=name[0]=='v';c->osz=strstr(name,"wprintf")||strstr(name,"nwprintf")?2:1;c->console=!strcmp(name,"printf")||!strcmp(name,"fprintf")||!strcmp(name,"wprintf");if(c->console)c->osz=1;
 int isz=(!strcmp(name,"wprintf")||strstr(name,"wprintf")||strstr(name,"nwprintf"))?2:1;
 snprintf(c->id,sizeof c->id,"%s:%s",name,mode);
 uint64_t dst=T58_BEGIN+0xfff,va=T58_BEGIN+0x3ffd,fmt=T58_BEGIN+0x7000,str=T58_BEGIN+0x9000,stack=T58_BEGIN+0xa800,rsa=T58_BEGIN+0xb000,ovf=T58_BEGIN+0xc000,cap=64;
 const char*format="%d";uint64_t gp[12]={42,str,7,8,9,10,11,12,13,14,15,16};uint64_t fp[9]={0};double f=1.25;memcpy(fp,&f,8);for(unsigned i=1;i<9;i++)fp[i]=fp[0];
 if(!strcmp(mode,"literal"))format="Hello %%!";
 if(!strcmp(mode,"empty"))format="";
 if(!strcmp(mode,"truncate")){format="abcdef";cap=4;}
 if(!strcmp(mode,"one")){format="abcdef";cap=1;}
 if(!strcmp(mode,"zero")){format="%d";cap=0;}
 if(!strcmp(mode,"invalid-output"))dst=END-1;
 if(!strcmp(mode,"null-output"))dst=0;
 if(!strcmp(mode,"float"))format="%.2f";
 if(!strcmp(mode,"mixed"))format="%d:%.2f";
 if(!strcmp(mode,"overflow-gp"))format="%d%d%d%d%d%d%d%d";
 if(!strcmp(mode,"overflow-fp"))format="%f%f%f%f%f%f%f%f%f";
 if(!strcmp(mode,"star")){format="%*.*s";gp[0]=7;gp[1]=3;gp[2]=str;}
 if(!strcmp(mode,"string")||!strcmp(mode,"long")||!strcmp(mode,"alias-string-forward")||!strcmp(mode,"alias-string-backward")||!strcmp(mode,"alias-padding")){format=!strcmp(mode,"alias-padding")?"%8s":"%s";gp[0]=str;}
 if(!strcmp(mode,"alias-string-forward")){str=dst-1;gp[0]=str;}
 if(!strcmp(mode,"alias-string-backward")){str=dst+1;gp[0]=str;}
 if(!strcmp(mode,"alias-padding")){str=dst;gp[0]=str;}
 if(!strcmp(mode,"alias-format")){fmt=dst;format="ab%d";}
 if(!strcmp(mode,"alias-format-future")){fmt=dst-2*(uint64_t)isz;format=(!strcmp(name,"sprintf")||!strcmp(name,"vsprintf"))?"%nABcdef":"ABcd%d";cap=8;}
 if(!strcmp(mode,"alias-va")){dst=va;format="%d/%d";}
 if(!strcmp(mode,"alias-va-tail")){dst=va+8;format="%d/%d/%d/%d/%d/%d/%d";}
 if(!strcmp(mode,"alias-rsa")){dst=rsa;format="%20d:%d";}
 if(!strcmp(mode,"alias-stack")){dst=stack+8;format="%d:%d:%d:%d:%d:%d";}
 if(c->console)dst=T58_BEGIN+0x2000;
 c->dst=dst;c->va=va;
 text(g,str,"abcdef",isz==2);
 if(!strcmp(mode,"long")){char large[2049];memset(large,'x',2048);large[2048]=0;text(g,str,large,isz==2);cap=4096;}
 text(g,fmt,format,isz==2);
 for(unsigned i=0;i<6;i++)put(g,rsa+i*8,gp[i],8);
 for(unsigned i=0;i<8;i++)put(g,rsa+48+i*16,fp[i],8);
 for(unsigned i=0;i<8;i++)put(g,ovf+i*8,gp[i+4],8);
 /* FP overflow reuses the same overflow area as the ABI. */
 if(!strcmp(mode,"overflow-fp"))put(g,ovf,fp[8],8);
 put(g,va,0,4);put(g,va+4,48,4);put(g,va+8,ovf,8);put(g,va+16,rsa,8);
 for(unsigned i=0;i<12;i++)put(g,stack+8+i*8,gp[i],8);
 if(!strcmp(mode,"invalid-format"))fmt=END;
 uint64_t*a=c->args;a[7]=stack;a[5]=dst;a[4]=cap;a[3]=fmt;
 if(c->is_va){a[2]=va;if(!strcmp(name,"vsprintf")){a[4]=fmt;a[3]=va;}if(!strcmp(name,"vsnprintf_s")){a[3]=cap?cap-1:0;a[2]=fmt;a[10]=va;}}
 else if(c->console){int stream=!strcmp(name,"fprintf");a[5]=stream?1:fmt;a[4]=stream?fmt:gp[0];a[3]=stream?gp[0]:gp[1];a[2]=stream?gp[1]:gp[2];a[10]=stream?gp[2]:gp[3];a[11]=stream?gp[3]:gp[4];}
 else if(!strcmp(name,"sprintf")){a[4]=fmt;a[3]=gp[0];a[2]=gp[1];a[10]=gp[2];a[11]=gp[3];}
 else {a[2]=gp[0];a[10]=gp[1];a[11]=gp[2];}
 /* The stack begins after the captured remaining GP arguments. */
 unsigned consumed=c->is_va?0:!strcmp(name,"sprintf")||!strcmp(name,"fprintf")?4:c->console?5:3;
 for(unsigned i=0;i<12-consumed;i++)put(g,stack+8+i*8,gp[consumed+i],8);
 memcpy(t58_model_guest+T58_BEGIN,g+T58_BEGIN,T58_BYTES);
 record=c;t58_model_running=1;t58_logs_clear(1);LiftHleResult result={0};c->ret=t58_model_hle_dispatch_frame(name,a,&result);t58_model_running=0;record=0;
 memcpy(c->expected,t58_model_guest+T58_BEGIN,T58_BYTES);
 for(unsigned i=0;i<T58_BYTES;){if(!c->mask[i]){i++;continue;}unsigned first=i++;uint64_t order=c->order[first];while(i<T58_BYTES&&c->mask[i]){if(c->order[i]<order)order=c->order[i];i++;}CHECK(c->count<17);c->writes[c->count++]=(T58Write){T58_BEGIN+first,i-first,order};}
 for(unsigned i=1;i<c->count;i++){T58Write v=c->writes[i];unsigned j=i;while(j&&c->writes[j-1].order>v.order){c->writes[j]=c->writes[j-1];j--;}c->writes[j]=v;}
 t58_logs_clear(0);
}
extern void host_shim_hit(const void*,uint64_t,LiftHleCall*);
uint64_t t58_execute(T58Case*c){LiftHleResult result={0};if(!strcmp(c->route,"outer")){LiftHleCall call={0};memcpy(call.args,c->args,sizeof c->args);host_shim_hit((void*)42,t58_site(c->name),&call);return call.result.value;}return hle_dispatch_frame(c->name,c->args,&result);}
