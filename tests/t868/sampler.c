#include "lift_session.h"
#include <stdio.h>
#include <string.h>
#include <assert.h>
#include <stdlib.h>
static unsigned frames;extern void stress_publish(uint64_t);
static int profile(char *buf,size_t cap,void *arg){(void)arg;return snprintf(buf,cap,"PROFILE valid=0 frames=%u",frames);}
static unsigned reports(void){char buf[16384];FILE *f=fopen("telemetry.log","r");assert(f);size_t n=fread(buf,1,sizeof(buf)-1,f);buf[n]=0;fclose(f);unsigned count=0;for(char *p=buf;(p=strstr(p,"BOUNDARY_STALL"));p++)count++;return count;}
int main(int argc,char **argv){
 assert(lift_session_start("session.partial","00000000000000000000000000000077",1,2));
 assert(lift_session_attach_path("telemetry.log"));lift_profile_register(profile,NULL);stress_publish(42);
 assert(lift_profile_sample(100,0));assert(!reports());assert(lift_profile_sample(20099,0));assert(!reports());
 if(argc>1 && atoi(argv[1])){
  frames=1;assert(lift_profile_sample(20100,0));assert(!reports());assert(lift_profile_sample(40099,0));assert(!reports());assert(lift_profile_sample(40100,0));
 }else assert(lift_profile_sample(20100,0));
 assert(reports()==1);assert(lift_profile_sample(70000,0));assert(reports()==1);lift_session_end();puts("SAMPLER_PASS single_stall coherent_record persisted");
}
