#include "active.h"
#include <assert.h>
static Me1PadSampler installed;
static uint64_t now;
void me1_pad_neutral(Me1PadSample *s){memset(s,0,sizeof *s);s->lx=s->ly=s->rx=s->ry=128;}
void me1_io_set_pad_sampler(Me1PadSampler s){installed=s;}
static uint64_t clock_us(void){return now;}
int main(void){
 unsigned char b[8]={0,0,0,0,128,128,128,128};
 assert(!t2450_delivered(b,8,1));assert(t2450_arm(clock_us));assert(!t2450_arm(clock_us));
 unsigned xs[]={0,128,255,128,128};
 for(unsigned i=0;i<5;i++){now=i*2000000ull;Me1PadSample s;assert(installed(&s));assert(s.lx==xs[i]&&s.connected&&s.buttons==0);b[4]=s.lx;assert(t2450_delivered(b,8,1)==(i<4?i+1:4));assert(!t2450_delivered(b,7,1));assert(!t2450_delivered(b,8,0));b[5]=0;assert(!t2450_delivered(b,8,1));b[5]=128;}
 return 0;
}
