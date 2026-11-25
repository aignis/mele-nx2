
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "lift_hle_io.h"
extern volatile uint32_t t130_pad_request,t130_pad_ack;
volatile uint64_t e2_guest_blocks;
volatile unsigned lift_fast_hle_calls;
uint64_t lift_render_flips(void){return 0;}
static uint8_t arena[4096];
static uint64_t clock_us;
uint32_t me1_pad_get_buttons(void){return 0;}
static uint64_t time_us(void){return clock_us;}
static uint64_t call(const char* name,uint64_t handle,uint64_t output,uint64_t count){
 uint64_t a[38]={0},ret=~0ULL;a[5]=handle;a[4]=output;a[3]=count;
 if(!me1_io_hle(name,a,arena,sizeof(arena),&ret))return ~0ULL;
 return ret;
}
int main(int argc,char**argv){
 int negative=argc>1;unsetenv("ME1_PAD_SCRIPT");setenv("ME1_CROSS_PERIODIC","0",1);
 me1_io_reset();me1_io_set_time_us(time_us);me1_io_set_strict(1);
 if(call("scePadInit",0,0,0)!=0)return 1;
 uint64_t handle=call("scePadOpen",0x10000001,0,0);if(handle!=1)return 2;
 const uint64_t times[]={0,1100000,2100000,3100000};
 const uint32_t expected[]={0,0x40,0,0};unsigned rising=0,confirm=0,previous=0,mismatch=0;
 for(unsigned i=0;i<4;i++){
  if(i==1){const char* root=getenv("T130_CONTROL_ROOT");if(root){char path[4096];snprintf(path,sizeof(path),"%s/pad.once",root);FILE* f=fopen(path,"w");if(!f)return 6;fprintf(f,"%x\n",negative?0x4040:0x40);fclose(f);}else t130_pad_request=0x80000000u|(negative?0x4040:0x40);}
  clock_us=times[i];memset(arena+128,0xcc,128);
  const char* api=i==3?"scePadReadState":"scePadRead";
  uint64_t ret=call(api,handle,128,1);uint32_t buttons;memcpy(&buttons,arena+128,4);
  rising+=!!((buttons&0x40)&&!(previous&0x40));confirm+=!!(buttons&0x4000);
  mismatch+=buttons!=expected[i]||ret!=(i==3?0:1)||arena[128+76]!=1||arena[128+120]!=0xcc;
  printf("T130_SAMPLE index=%u api=%s us=%llu buttons=0x%x expected=0x%x ret=%llu connected=%u guard=%u\n",
    i,api,(unsigned long long)clock_us,buttons,expected[i],(unsigned long long)ret,arena[128+76],arena[128+120]);
  previous=buttons;
 }
 printf("T130_SEQUENCE down_rising_edges=%u confirm_samples=%u mismatches=%u scope=HLE_only_no_selector_or_frame\n",rising,confirm,mismatch);
 if(t130_pad_ack!=1)return 5;
 if(rising!=1||confirm||mismatch)return negative?42:3;
 return negative?4:0;
}
