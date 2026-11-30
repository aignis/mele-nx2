#include <stdint.h>
#include <stddef.h>
#include <assert.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
static char directory[256];static int fail_write,fail_sync,markers;
static ssize_t io_write(int fd,const void*p,size_t n){if(fail_write){errno=ENOSPC;return -1;}if(n>17)n=17;return write(fd,p,n);}
static int io_sync(int fd){if(fail_sync){errno=EIO;return -1;}return fsync(fd);}
static int lift_session_path(char*out,size_t cap,const char*n){return snprintf(out,cap,"%s/%s",directory,n)>0;}
static void sync_dir(const char*p){(void)p;}
static void lift_session_boot_trace(const char*a,int64_t b,int c,const char*d){(void)a;(void)b;(void)c;(void)d;markers++;}
#define write io_write
#define fsync io_sync
#include "raw_record.inc"
#include "writer.inc"
#undef write
#undef fsync
int main(int argc,char**argv){
 int mode=argc>1?atoi(argv[1]):0;strcpy(directory,"/tmp/pf-writer-XXXXXX");assert(mkdtemp(directory));
 assert(lift_pf_open());unsigned char b[144];for(unsigned i=0;i<sizeof b;i++)b[i]=(unsigned char)i;
 if(mode==1)fail_write=1;if(mode==2)fail_sync=1;
 int ok=lift_pf_write(b,sizeof b,0);assert(ok==(mode==0));
 fail_write=fail_sync=0;lift_pf_close(ok);
 char name[512];lift_session_path(name,sizeof name,ok?"guest-functions.bin":"guest-functions.partial");
 int fd=open(name,O_RDONLY);assert(fd>=0);unsigned char out[144];ssize_t n=read(fd,out,sizeof out);assert(n==(mode==1?0:144));if(n)assert(!memcmp(b,out,sizeof b));close(fd);
 if(mode)assert(markers>=2);
 unlink(name);rmdir(directory);puts("PASS actual raw_record writer: short writes, ENOSPC, fsync failure, retained partial");
}
