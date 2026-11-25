#define main probe_application_main
#include "source/main.c"
#undef main
#include <stdlib.h>
#include <assert.h>
static int writes,write_failure,fsync_failure;
ssize_t __real_write(int,const void*,size_t);
int __real_fsync(int);
ssize_t __wrap_write(int f,const void*b,size_t n){
 if(write_failure){errno=ENOSPC;return -1;}
 if(writes++==0){errno=EINTR;return -1;}
 return __real_write(f,b,n>3?3:n);
}
int __wrap_fsync(int f){if(fsync_failure){errno=EIO;return -1;}return __real_fsync(f);}
int main(void){
 char name[]="/tmp/multicore-log-XXXXXX";fd=mkstemp(name);assert(fd>=0);
 record("FIRST %d\n",7);persist();assert(!io_error);assert(!close(fd));
 fd=open(name,O_WRONLY|O_APPEND);assert(fd>=0);record("SECOND %d\n",8);persist();assert(!io_error);assert(!close(fd));
 int input=open(name,O_RDONLY);char b[64]={0};assert(read(input,b,sizeof(b)-1)==17);assert(!strcmp(b,"FIRST 7\nSECOND 8\n"));assert(!close(input));
 fd=open(name,O_WRONLY|O_APPEND);assert(fd>=0);fsync_failure=1;persist();assert(io_error==EIO);
 fsync_failure=0;write_failure=1;record("THIRD\n");assert(io_error==ENOSPC);close(fd);fd=-1;unlink(name);
 puts("PERSISTENCE_PASS real_fsync append short_write EINTR fsync_error write_error");return 0;
}
