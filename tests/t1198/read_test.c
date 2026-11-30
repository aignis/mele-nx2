#include "poll_trace.c"
#include <sys/mman.h>
#include <assert.h>
unsigned char *guest;
int me1_current_slot(void){return 7;}
int __real_main(int n,char**v){
 (void)n;(void)v;guest=mmap(0,0x10000,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(guest!=MAP_FAILED);
 *(uint64_t*)(guest+0x2000)=0x6da48c;*(uint64_t*)(guest+0x1000)=0x3000;*(uint64_t*)(guest+0x3088)=0x123456;
 unsigned offsets[]={0xa8,0xac,0xb4,0xd0};for(unsigned i=0;i<4;i++)*(uint32_t*)(guest+0x1000+offsets[i])=i+10;
 PollFrame f,nested;poll_enter(&f,0x123456,0x654321,0x1000,55,66,0x3000,0x2000);assert(f.id&&f.mask==15&&f.before[2]==12);
 poll_enter(&nested,0x123456,0x654321,0x1000,77,88,0x3000,0x2000);assert(nested.id!=f.id);poll_leave(&nested,1);poll_leave(&f,0);
 assert(completed==2);uint64_t x=0;assert(!read_guest(UINT64_MAX,&x,8));assert(!read_guest(0xe0000000,&x,8));
 assert(mprotect(guest+0x4000,4096,PROT_NONE)==0);assert(!read_guest(0x4000,&x,8));
 poll_enter(&f,0x123456,0x654321,0x4000,55,66,0x3000,0x2000);assert(f.mask==0);poll_leave(&f,0);assert(invalid==2);
 puts("READ_TEST PASS valid protected overflow out_of_arena nested pairing");return 0;
}
int main(int n,char**v){setenv("HOST_POLL_TRACE","1",1);return __wrap_main(n,v);}
