#define _GNU_SOURCE
#include <assert.h>
#include <sys/mman.h>
#include <stdlib.h>
#include <string.h>
#include "../../runtime/switch/source/lift_render_job.c"
int t267_pad_owns(void){return 1;}
int main(int argc,char **argv){
 assert(argc==2);g_guest_size=4*65536;g_guest=mmap(0,g_guest_size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(g_guest!=MAP_FAILED);
 setenv("T283_HISTORY","1",1);setenv("ME1_JOBDUMP","1",1);setenv("ME1_JOBDUMP_DIR",argv[1],1);
 ((uint8_t*)g_guest)[65536+10]=42;LiftRenderSpan span={65536,2};jobdump_write(1,&span,1);
 ((uint8_t*)g_guest)[65536+10]=0;((uint8_t*)g_guest)[2*65536+7]=73;jobdump_write(2,&span,1);
 jobdump_write(3,&span,1);return 0;
}
