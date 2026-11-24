#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/syscall.h>
#include "lift_wait_graph.h"
#define LIFT_GUEST_SIZE 4096
static uint64_t arena[512];static uint8_t *guest=(uint8_t*)arena;
static int me1_current_slot(void){return 0;}
static uint64_t test_clock=1;
uint64_t lift_wait_clock_ns(int x){(void)x;return test_clock;}
int lift_wg_read(int s,LiftWgSnapshot *x){(void)s;memset(x,0,sizeof *x);return 1;}
#include "owner_probe.h"
int main(void){
 assert(owner_range(4088,8,4096));assert(!owner_range(4089,8,4096));assert(!owner_range(UINT64_MAX,8,4096));assert(!owner_range(0,4097,4096));
 assert(owner_slot(0)==-2);assert(owner_slot(0x100)==-1);assert(owner_slot(1)==0);assert(owner_slot(48)==47);assert(owner_slot(49)==-2);assert(owner_slot(0x8000000000000012ull)==17);
 setenv("ME1_OWNER_WORD","16",1);setenv("ME1_OWNER_DEPTH","24",1);setenv("ME1_OWNER_STACK_LO","128",1);setenv("ME1_OWNER_STACK_HI","1024",1);setenv("ME1_OWNER_CODE_LO","1",1);setenv("ME1_OWNER_CODE_HI","64",1);
 owner_init();assert(owner_cfg.enabled);assert(owner_stack_range(1008,16));assert(!owner_stack_range(1009,16));assert(!owner_stack_range(127,8));
 for(unsigned i=0;i<5;i++){const char *bad[]={"17","4096","18446744073709551616","-1","16junk"};setenv("ME1_OWNER_WORD",bad[i],1);owner_init();assert(!owner_cfg.enabled);}
 setenv("ME1_OWNER_WORD","16",1);setenv("ME1_OWNER_DEPTH","26",1);owner_init();assert(!owner_cfg.enabled);setenv("ME1_OWNER_DEPTH","24",1);owner_init();assert(owner_cfg.enabled);
 arena[2]=0x8000000000000012ull;arena[3]=2;assert(owner_word()==0x8000000000000012ull);assert(owner_depth()==2);
 arena[160/8]=192;arena[168/8]=32;arena[192/8]=0;arena[200/8]=33;owner_chain(160,128,1,0);owner_chain(UINT64_MAX,128,2,0);owner_chain(120,128,3,0);owner_observe();owner_capture(NULL);
 setenv("ME1_OWNER_RING_BASE","256",1);setenv("ME1_OWNER_RING_CHANNELS","32",1);owner_ring_init();assert(owner_cfg.ring_enabled);
 *(uint32_t*)(guest+256+0x74)=16;*(uint32_t*)(guest+256+0x78)=4096;*(uint32_t*)(guest+256+0x7c)=1024;*(uint32_t*)(guest+256+0x84)=8192;*(uint32_t*)(guest+256+0x88)=1;*(uint32_t*)(guest+32)=8;guest[256+0x67]=1;
 OwnerRing rg=owner_ring_read();assert(rg.blocks==16 && rg.grain==4096 && rg.minimum==1024 && rg.write_byte==8192 && rg.read_block==1 && rg.channels==8 && rg.enabled==1);
 for(unsigned i=0;i<3;i++){const char *bad[]={"257","4096","18446744073709551615"};setenv("ME1_OWNER_RING_BASE",bad[i],1);owner_ring_init();assert(!owner_cfg.ring_enabled);}
 uint64_t a[19]={0};a[2]=256;a[10]=48000;a[11]=2;me1_owner_audio_end("sceAudioOutOpen",a,0x20000000,1);a[5]=0x20000000;a[4]=128;test_clock=100;uint64_t begin=me1_owner_audio_begin("sceAudioOutOutput",a);test_clock=5333434;me1_owner_audio_end("sceAudioOutOutput",a,2048,begin);test_clock=5333500;begin=me1_owner_audio_begin("sceAudioOutOutput",a);test_clock=10666768;me1_owner_audio_end("sceAudioOutOutput",a,256,begin);
 assert(owner_audio[0].completed==2 && owner_audio[0].submitted_frames==512 && owner_audio[0].channels==8 && owner_audio[0].gaps[2]==1 && !owner_audio[0].errors);owner_audio_dump(test_clock);
 setenv("ME1_OWNER_CALLBACK_RETURN","32",1);setenv("ME1_OWNER_THRESHOLD_BACK","32",1);owner_callback_init();assert(owner_cfg.callback_enabled);*(uint32_t*)(guest+128)=123456;owner_chain(160,128,4,0);
 setenv("ME1_OWNER_THRESHOLD_BACK","1048580",1);owner_callback_init();assert(!owner_cfg.callback_enabled);setenv("ME1_OWNER_THRESHOLD_BACK","32",1);setenv("ME1_OWNER_CALLBACK_RETURN","64",1);owner_callback_init();assert(!owner_cfg.callback_enabled);
 test_clock+=100;begin=me1_owner_audio_begin("sceAudioOutOutput",a);test_clock+=10;me1_owner_audio_end("sceAudioOutOutput",a,0x80260000,begin);assert(owner_audio[0].errors==1 && owner_audio[0].submitted_frames==512 && !owner_audio[0].inflight);
 a[4]=0;begin=me1_owner_audio_begin("sceAudioOutOutput",a);me1_owner_audio_end("sceAudioOutOutput",a,0,begin);assert(owner_audio[0].drains==1 && owner_audio[0].submitted_frames==512 && owner_audio[0].gap_min==0);
 test_clock+=100;begin=me1_owner_audio_begin("sceAudioOutOutput",a);test_clock+=100;me1_owner_audio_end("sceAudioOutOutput",a,0,begin);assert(owner_audio[0].gap_min==0);
 a[2]=256;a[10]=48000;a[11]=2;me1_owner_audio_end("sceAudioOutOpen",a,0x20000000,1);assert(owner_audio[0].opens==2 && !owner_audio[0].completed && !owner_audio[0].errors && !owner_audio[0].submitted_frames);
 puts("OWNER_RING_AND_CADENCE_CONTRACT_PASS");
 puts("OWNER_RANGE_AND_CHAIN_CONTRACT_PASS");return 0;
}
