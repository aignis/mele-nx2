#include "lift_session.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include <unistd.h>
static int calls;
void t63_gate_format(char* out,size_t cap){++calls;snprintf(out,cap,"T63 effective=0 submit=123");}
int main(){
 char path[128],extra[128];snprintf(path,sizeof path,"/tmp/t63-session-%d",getpid());snprintf(extra,sizeof extra,"/tmp/t63-profile-%d",getpid());
 assert(lift_session_start(path,"0123456789abcdef0123456789abcdef",1,2));assert(lift_session_attach_path(extra));
 assert(calls==0);assert(lift_profile_sample(1,0));assert(calls==1);assert(lift_profile_sample(2,1));assert(calls==2);assert(!lift_profile_sample(3,0));assert(calls==2);lift_session_end();
 FILE* f=fopen(extra,"r");assert(f);char text[4096]={0};assert(fread(text,1,sizeof(text)-1,f)>0);fclose(f);
 char* a=strstr(text,"T63 effective=0 submit=123");assert(a&&strstr(a+1,"T63 effective=0 submit=123"));unlink(path);unlink(extra);puts("T63 SAMPLER CADENCE PASS");
}
