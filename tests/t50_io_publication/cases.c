#include "cases.h"
#include "lift_hle_io.h"
#include "lift_sync.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define REQUIRE(x) do{if(!(x)){fprintf(stderr,"CASE_FAIL %d %s\n",__LINE__,#x);abort();}}while(0)
static unsigned text_length;static int reply;
static uint64_t now(void){return 0x123456789abcULL;}
static int sampler(Me1PadSample*s){REQUIRE(lift_sync_depth==1);me1_pad_neutral(s);return 1;}
int me1_swkbd_open(const uint16_t*t,uint32_t n){(void)t;(void)n;return 1;}
int me1_swkbd_poll(uint16_t*t,uint32_t max){if(reply==ME1_SWKBD_ACCEPTED){REQUIRE(text_length<=max);for(unsigned i=0;i<text_length;i++)t[i]=(uint16_t)('A'+i%26);t[text_length]=0;}return reply;}
uint32_t me1_swkbd_close(void){return 0;}
uint64_t t50_call(const char*name,uint8_t*guest,uint64_t*args){uint64_t ret=0xdeadbeef;REQUIRE(me1_io_hle(name,args,guest,0x100000000ULL,&ret)==1);return ret;}
static void put16(uint8_t*p,uint16_t x){memcpy(p,&x,2);}static void put32(uint8_t*p,uint32_t x){memcpy(p,&x,4);}static void put64(uint8_t*p,uint64_t x){memcpy(p,&x,8);}
void t50_prepare(const char*id,uint8_t*guest,uint64_t address,T50Case*c){
 memset(c,0,sizeof *c);c->address=address;c->args[5]=address;c->ret=0;
 me1_io_reset();me1_io_set_strict(0);me1_io_set_pad_sampler(sampler);me1_io_set_time_us(now);
 if(!strcmp(id,"controller")){c->name="scePadGetControllerInformation";c->args[5]=1;c->args[4]=address;c->size=28;float f=1.0f;memcpy(c->expected,&f,4);put16(c->expected+4,1920);put16(c->expected+6,942);c->expected[8]=c->expected[9]=c->expected[11]=c->expected[12]=1;}
 else if(!strcmp(id,"initial")){c->name="sceUserServiceGetInitialUser";c->size=4;put32(c->expected,0x10000001);}
 else if(!strcmp(id,"event")){c->name="sceUserServiceGetEvent";c->size=8;put32(c->expected+4,0x10000001);}
 else if(!strcmp(id,"users")){c->name="sceUserServiceGetLoginUserIdList";c->size=16;put32(c->expected,0x10000001);for(int i=1;i<4;i++)put32(c->expected+4*i,0xffffffff);}
 else if(!strncmp(id,"name",4)){c->name="sceUserServiceGetUserName";c->args[5]=0x10000001;c->args[4]=address;c->args[3]=!strcmp(id,"name1")?1:!strcmp(id,"name4")?4:32;c->size=c->args[3]<8?c->args[3]:8;memcpy(c->expected,"Shepard",c->size-1);}
 else if(!strcmp(id,"color")){c->name="sceUserServiceGetUserColor";c->args[5]=0x10000001;c->args[4]=address;c->size=4;}
 else if(!strncmp(id,"audio",5)){uint64_t a[38]={0};t50_call("sceAudioOutInit",guest,a);a[2]=256;a[10]=48000;a[11]=1;uint64_t port=t50_call("sceAudioOutOpen",guest,a);REQUIRE(port==0x20000000ULL);c->args[5]=port;c->args[4]=address;
  if(!strcmp(id,"audio-state")){c->name="sceAudioOutGetPortState";c->size=32;put16(c->expected,1);c->expected[2]=2;put16(c->expected+4,127);}else{c->name="sceAudioOutGetLastOutputTime";c->size=8;put64(c->expected,now());}}
 else if(!strncmp(id,"ime",3)||!strcmp(id,"result")){
  const uint64_t param=0x20000;uint32_t max=2048;memset(guest+param,0,96);memcpy(guest+param+0x24,&max,4);memcpy(guest+param+0x28,&address,8);
  text_length=!strcmp(id,"ime-empty")?0:!strcmp(id,"ime-max")?2048:3;reply=!strcmp(id,"result")?ME1_SWKBD_CANCELLED:ME1_SWKBD_ACCEPTED;
  uint64_t a[38]={0};a[5]=param;REQUIRE(t50_call("sceImeDialogInit",guest,a)==0);
  if(!strcmp(id,"result")){REQUIRE(t50_call("sceImeDialogGetStatus",guest,a)==2);c->name="sceImeDialogGetResult";c->size=16;put32(c->expected,1);}
  else{c->name="sceImeDialogGetStatus";c->args[5]=0;c->ret=2;c->size=2*(text_length+1);for(unsigned i=0;i<text_length;i++)put16(c->expected+2*i,(uint16_t)('A'+i%26));}
 }
 else if(!strcmp(id,"locale")){c->name="localeconv";c->address=0x0c003800;c->ret=c->address;c->size=256;for(int i=0;i<10;i++)put64(c->expected+8*i,c->address+(i?0x82:0x80));memset(c->expected+0x50,127,14);c->expected[0x80]='.';}
 else REQUIRE(0);
}
