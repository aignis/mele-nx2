#include "lift_fixed720_decode.h"
#include <assert.h>
#include <stdlib.h>
static unsigned calls,bytes;static char output[20000];
static int sink(const char *s,size_t n){assert(n<sizeof output);memcpy(output,s,n);output[n]=0;calls++;bytes+=n;return 1;}
int main(void){
 uint64_t f[32]={0};unsigned char g[64]={0};
 Fixed720Event e=fixed720_decode(0xe47c28,f,g,sizeof g,100,7);
 assert(e.v[0]==UINT64_MAX && e.v[10]==UINT64_MAX);
 unsigned char *arena=calloc(1,0x2770340);assert(arena);
 uint32_t one=1,pct=0x4285570a,width=1920,height=1080;uint64_t view=0x200;
 memcpy(arena+0x2770330,&one,4);memcpy(arena+0x2770324,&one,4);memcpy(arena+0x2770328,&pct,4);
 f[20]=0x100;memcpy(arena+0x100+0x590,&one,4);f[25]=0x1000;f[12]=width;f[21]=1280;
 memcpy(arena+0x1000-0x218,&view,8);arena[0x220]=0x40;memcpy(arena+0x1000-0x140,&height,4);
 e=fixed720_decode(0xe47cb3,f,arena,0x2770340,100,7);
 assert(e.v[0]==1&&e.v[1]==1&&e.v[2]==pct&&e.v[6]==1&&e.v[10]==0x40&&e.v[12]==1920&&e.v[13]==1080&&e.v[14]==1280);
 assert(!memcmp(arena+0x2770330,&one,4));free(arena);
 for(unsigned i=0;i<100;i++){e.v[0]=i;fixed720_note(e);}
 fixed720_drain(4999999,sink);assert(!calls);
 fixed720_drain(5000000,sink);assert(calls==1);
 assert(strstr(output,"seen=100 suppressed=96 lost=0"));
 assert(strstr(output,"thread=7 seq=100 site=e47cb3"));
 fixed720.lock=1;fixed720_note(e);fixed720.lock=0;
 fixed720_drain(10000000,sink);assert(strstr(output,"lost=1"));
 for(unsigned i=3;i<3000;i++)fixed720_drain((uint64_t)i*5000000,sink);
 assert(bytes<=524288);puts("PASS correlation, 5s, four transitions, contention loss, 512KiB budget, invalid reads");
}
