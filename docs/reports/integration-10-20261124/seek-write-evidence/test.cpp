#define T8_VMA_TEST_SEEK_WRITE
#include <unistd.h>
#include <fcntl.h>
#include <cerrno>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cassert>
static unsigned calls;static bool interrupt=true,fail=false;
extern "C" ssize_t __real_write(int,const void*,size_t);
extern "C" ssize_t __wrap_write(int fd,const void *p,size_t n){++calls;if(fail){errno=EIO;return -1;}if(interrupt){interrupt=false;errno=EINTR;return -1;}return __real_write(fd,p,n>2?2:n);}
ssize_t positioned_write(int fd,const char *data,size_t size,size_t offset) {
#if defined(__SWITCH__) || defined(T8_VMA_TEST_SEEK_WRITE)
 // Each preopened JSON fd has one serialized writer; libounce has no pwrite.
 const off_t position=lseek(fd,off_t(offset),SEEK_SET);
 if(position!=off_t(offset)){if(position>=0)errno=EIO;return -1;}
 return write(fd,data,size);
#else
 return pwrite(fd,data,size,off_t(offset));
#endif
}
bool write_all(int fd,const char *data,size_t size,bool positioned,size_t offset=0){
 unsigned interrupted=0;while(size){ssize_t n=positioned?positioned_write(fd,data,size,offset):write(fd,data,size);if(n<0&&errno==EINTR&&interrupted++<16)continue;if(n<=0){if(!n)errno=EIO;return false;}data+=n;size-=size_t(n);offset+=size_t(n);}return true;
}

int main(){char p0[]="/tmp/seek0-XXXXXX",p1[]="/tmp/seek1-XXXXXX";int a=mkstemp(p0),b=mkstemp(p1);assert(a>=0&&b>=0);assert(__real_write(a,"old padding",11)==11);assert(__real_write(b,"other padding",13)==13);assert(write_all(a,"ABC",3,true,0));assert(write_all(b,"1234",4,true,0));assert(write_all(a,"DEF",3,true,3));assert(ftruncate(a,6)==0&&ftruncate(b,4)==0);char x[16]={},y[16]={};assert(pread(a,x,16,0)==6&&pread(b,y,16,0)==4);assert(!strcmp(x,"ABCDEF")&&!strcmp(y,"1234"));fail=true;assert(!write_all(a,"bad",3,true,0));assert(errno==EIO);assert(!write_all(-1,"bad",3,true,0)&&errno==EBADF);assert(fsync(a)==0&&fsync(b)==0);close(a);close(b);unlink(p0);unlink(p1);printf("SEEK_SERIALIZED_FDS_SHORT_EINTR_AND_FAILURE_PASS calls=%u\n",calls);}
