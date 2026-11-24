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
uint64_t lift_wait_clock_ns(int x){(void)x;return 1;}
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
 puts("OWNER_RANGE_AND_CHAIN_CONTRACT_PASS");return 0;
}
