/* SPDX-License-Identifier: MIT */
#include "lift_calibration.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
static unsigned char memory[0x20000];static int fault,change;
static int rd(void *unused,uint64_t a,void *p,size_t n){(void)unused;if(fault || a>sizeof memory || n>sizeof memory-a)return 0;if(change && a==0x100){uint64_t z=0;memcpy(memory+a,&z,8);}memcpy(p,memory+a,n);return 1;}
static void q(uint64_t a,uint64_t v){memcpy(memory+a,&v,8);}
static void obj(uint64_t a,uint32_t id,uint64_t cls){memcpy(memory+a+0x50,&id,4);q(a+0x58,cls);}
static void nm(unsigned id,const char *s){strcpy((char*)memory+0x3000+id+12,s);}
int main(void){
 LiftCalCapture s;LiftCalEvent e={.us=1,.buttons=1,.axes={128,128,128,128,0,0},.connected=1},events[LIFT_CAL_EVENTS];unsigned count,dropped;
 lift_cal_start(&s,0);lift_cal_note(&s,&e);assert(!atomic_load(&s.count));
 lift_cal_start(&s,1);for(unsigned i=0;i<100000;i++)lift_cal_note(&s,&e);assert(atomic_load(&s.count)==1);
 e.us=2;e.buttons=0;lift_cal_note(&s,&e);assert(atomic_load(&s.count)==2);
 e.us=3;e.axes[0]++;lift_cal_note(&s,&e);assert(atomic_load(&s.count)==3);
 atomic_flag_test_and_set(&s.busy);e.buttons=2;lift_cal_note(&s,&e);assert(atomic_load(&s.dropped)==1);assert(!lift_cal_copy(&s,events,&count,&dropped));atomic_flag_clear(&s.busy);
 for(unsigned i=4;i<150;i++){e.us=i;e.buttons=i;lift_cal_note(&s,&e);}assert(lift_cal_copy(&s,events,&count,&dropped));assert(count==LIFT_CAL_EVENTS && dropped>=2 && !atomic_load(&s.enabled));
 lift_cal_start(&s,1);e.us=100;lift_cal_note(&s,&e);e.us=99;e.buttons++;lift_cal_note(&s,&e);assert(atomic_load(&s.dropped)==1);
 LiftCalLayout l={.image_size=0x1000,.arena_size=sizeof memory,.world_slot=0x100,.engine_slot=0x108,.names=0x200};q(0x100,0x800);q(0x108,0x900);q(0x200,0x3000);
 nm(32,"Class");nm(96,"World");nm(160,"SFXEngine");nm(224,"TheWorld");nm(288,"GameEngine");obj(0x500,32,0x500);obj(0x600,96,0x500);obj(0x700,160,0x500);obj(0x800,224,0x600);obj(0x900,288,0x700);
 LiftCalWitness w=lift_cal_witness(rd,0,&l);assert(w.valid && !strcmp(w.world_type,"World") && !strcmp(w.engine_type,"SFXEngine"));assert(w.reads<LIFT_CAL_READS && w.bytes<LIFT_CAL_BYTES);puts("TYPED_VALID_NOT_SCENE_READY");
 q(0x500+0x58,0x600);assert(!lift_cal_witness(rd,0,&l).valid);q(0x500+0x58,0x500);
 fault=1;assert(!lift_cal_witness(rd,0,&l).valid);fault=0;
 q(0x100,UINT64_MAX);assert(!lift_cal_witness(rd,0,&l).valid);q(0x100,0x800);
 q(0x200,UINT64_MAX);assert(!lift_cal_witness(rd,0,&l).valid);q(0x200,0x3000);
 memset(memory+0x3000+224+12,'x',110);assert(!lift_cal_witness(rd,0,&l).valid);nm(224,"TheWorld");
 change=1;assert(!lift_cal_witness(rd,0,&l).valid);
 puts("PASS disabled; stable100000 samples=1 event; releases/axes; contention; overflow; time reversal; valid typed layout; wrong metaclass; faults; corrupt pointers; long names; changed root");return 0;
}
