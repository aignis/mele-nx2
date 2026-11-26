#include "switch.h"
#include <assert.h>
#include <string.h>
#include <fcntl.h>
#include <unistd.h>
void lift_boot_debug(const char*p,size_t n){(void)p;(void)n;}
int fsdevTranslatePath(const char*p,FsFileSystem**fs,char*out){static FsFileSystem fake;*fs=&fake;strcpy(out,p);return 0;}
Result fsFsCreateFile(FsFileSystem*fs,const char*p,int64_t n,uint32_t flags){(void)fs;(void)n;(void)flags;int fd=open(p,O_WRONLY|O_CREAT|O_EXCL,0666);if(fd<0)return 1;close(fd);return 0;}
Result fsFsOpenFile(FsFileSystem*fs,const char*p,uint32_t mode,FsFile*out){(void)fs;assert(mode==(FsOpenMode_Write|FsOpenMode_Append));out->fd=open(p,O_WRONLY);return out->fd<0;}
Result fsFileWrite(FsFile*f,int64_t off,const void*p,uint64_t n,uint32_t opt){assert(opt==FsWriteOption_Flush);return pwrite(f->fd,p,n,off)!=(ssize_t)n||fsync(f->fd)!=0;}
