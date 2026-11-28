#define _GNU_SOURCE
#include "bounded_read.h"
#include <assert.h>
#include <errno.h>
#include <sys/mman.h>
#include <sys/uio.h>
#include <unistd.h>
static void change(void *p){*(unsigned char*)p^=1;}
int main(void){
 size_t page=(size_t)sysconf(_SC_PAGESIZE);
 uint8_t *base=mmap(0,page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
 assert(base!=MAP_FAILED);
 uint32_t commands[4]={0x80000000u,0x80000000u,0x80000000u,0x80000000u};
 memcpy(base+256,commands,sizeof commands);
 uint64_t addr=256;uint32_t bytes=sizeof commands;
 memcpy(base+32,&addr,8);memcpy(base+64,&bytes,4);
 uint32_t old_out[4]={0};struct iovec local={old_out,sizeof old_out},remote={base+256,sizeof commands};
 errno=0;ssize_t old=process_vm_readv(getpid(),&local,1,&remote,1,0);int old_errno=errno;
 printf("OLD_READER ret=%ld errno=%d bytes_equal=%d\n",(long)old,old_errno,!memcmp(old_out,commands,sizeof commands));
 assert(old==-1&&old_errno==ENOSYS); /* QEMU installed version, not native execution. */
 T899Arrays arrays;
 assert(t899_arrays(base,page*2,1,32,64,0,0,&arrays)==T899_OK);
 assert(arrays.address[0][0]==256&&arrays.size[0][0]==16);
 assert(arrays.address[1][0]==0&&arrays.size[1][0]==0);
 uint32_t out[4]={0};
 assert(t899_stable(base,page*2,arrays.address[0][0],out,arrays.size[0][0],0,0)==T899_OK);
 assert(!memcmp(out,commands,sizeof commands));
 printf("NEW_READER dcb_address=%llu dcb_size=%u ccb_null=1 bytes_equal=1\n",(unsigned long long)arrays.address[0][0],arrays.size[0][0]);
 assert(t899_stable(base,page*2,256,out,16,change,base+256)==T899_UNSTABLE);
 assert(t899_read(base,page*2,page*2,out,4)==T899_RANGE);
 assert(t899_read(base,page*2,UINT64_MAX,out,4)==T899_RANGE);
 assert(t899_read(base,page*2,0,out,4)==T899_RANGE);
 assert(t899_read(base,page*2,0,out,0)==T899_OK);
 assert(t899_read(base,page*2,256,out,T899_MAX_READ+1)==T899_LIMIT);
 assert(t899_arrays(base,page*2,17,32,64,0,0,&arrays)==T899_LIMIT);
 assert(t899_arrays(base,page*2,1,32,64,32,0,&arrays)==T899_RANGE);
 assert(!mprotect(base+page,page,PROT_NONE));
 assert(t899_read(base,page*2,page,out,4)==T899_UNREADABLE);
 assert(t899_read(base,page*2,page-2,out,4)==T899_UNREADABLE);
 puts("CONTROL_PASS mutation=reject invalid_ranges=reject unreadable=reject count_limit=reject partial_ccb=reject");
 munmap(base,page*2);return 0;
}
