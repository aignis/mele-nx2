#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/mman.h>
#include <stdlib.h>
unsigned hle_guard_hits;
uint64_t lift_fast_memcpy(uint8_t*,uint64_t,uint64_t,uint64_t);
uint64_t lift_fast_memmove(uint8_t*,uint64_t,uint64_t,uint64_t);
uint64_t lift_fast_memset(uint8_t*,uint64_t,uint64_t,uint64_t);
uint64_t lift_fast_wcscmp(uint8_t*,uint64_t,uint64_t,uint64_t);
#define CHECK(e) do { if (!(e)) { fprintf(stderr,"FAIL line %d: %s\n",__LINE__,#e); return 1; } } while(0)
int main(void) {
 size_t size=0xe0000000ULL;
 uint8_t *g=mmap(NULL,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS|MAP_NORESERVE,-1,0);
 CHECK(g!=MAP_FAILED);
 memcpy(g+0x100,"abcdef",7); CHECK(lift_fast_memcpy(g,0x101,0x100,5)==0x101); CHECK(!memcmp(g+0x100,"aabcde",6));
 memcpy(g+0x100,"abcdef",7); CHECK(lift_fast_memmove(g,0x100,0x101,5)==0x100); CHECK(!memcmp(g+0x100,"bcdeff",6));
 CHECK(lift_fast_memset(g,0x100,0x1a5,3)==0x100); CHECK(g[0x100]==0xa5 && g[0x102]==0xa5);
 CHECK(lift_fast_memcpy(g,0xe0000000,0,0)==0); CHECK(lift_fast_memmove(g,4,UINT64_MAX,1)==0); CHECK(lift_fast_memset(g,0xdfffffff,0,2)==0); CHECK(hle_guard_hits==3);
 CHECK(lift_fast_memset(g,0xdfffffff,0,0)==0xdfffffff);
 uint16_t x[]={0x8001,0},y[]={0xffff,0}; memcpy(g+0x200,x,4); memcpy(g+0x300,y,4);
 CHECK(lift_fast_wcscmp(g,0x200,0x300,0)==(uint64_t)(int64_t)(0x8001-0xffff));
 CHECK(lift_fast_wcscmp(g,0x200,0x200,0)==0); CHECK(lift_fast_wcscmp(g,UINT64_MAX,0x200,0)==0); CHECK(hle_guard_hits==4);
 puts("E2_FAST_LIBC_MEMORY_PASS"); munmap(g,size); return 0;
}
