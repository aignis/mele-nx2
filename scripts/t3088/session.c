#include "lift_session.h"
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
static uint64_t counter=7;
static int mode;
int lift_vc_present_boundary(uint64_t* id){*id=counter;return mode!=2;}
static int profile(char* p,size_t cap,void* ctx){(void)ctx;if(mode==1)++counter;return snprintf(p,cap,"PROFILE valid=1 frames=7");}
int main(int argc,char** argv){
 assert(argc==3);assert(lift_session_start(argv[1],"0123456789abcdef0123456789abcdef",1,2));
 assert(lift_session_attach_path(argv[2]));lift_profile_register(profile,0);
 assert(lift_profile_sample(5,0));mode=1;assert(lift_profile_sample(10,0));mode=2;assert(lift_profile_sample(15,0));
 FILE* f=fopen(argv[2],"r");char text[8192]={0};assert(f);assert(fread(text,1,sizeof(text)-1,f)>0);fclose(f);
 assert(strstr(text,"present_bridge_valid=1 present_before=7 present_after=7"));
 assert(strstr(text,"present_bridge_valid=0 present_before=7 present_after=8"));
 assert(strstr(text,"present_bridge_valid=0 present_before=8 present_after=8"));
 lift_session_end();
}
