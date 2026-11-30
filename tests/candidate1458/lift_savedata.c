/* SPDX-License-Identifier: GPL-2.0-or-later
 * PS4 layouts, lifecycle, CREATE/CREATE2 and error semantics adapted from
 * shadPS4 SaveData (see provenance.json). POSIX SD backend is this port's adapter. */
#include "lift_savedata.h"
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <dirent.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <pthread.h>
#define SD(x) (0x809f0000u+(x))
#define CD(x) (0x80b80000u+(x))
#define EQ(x) (!strcmp(n,x))
static pthread_mutex_t mutex=PTHREAD_MUTEX_INITIALIZER;
#ifdef __SWITCH__
static char root[512]="sdmc:/me1/savedata";
#else
static char root[512];
#endif
static int initialized,mounted,readonly,dialog_status,dialog_mode,dialog_result,dialog_button,dialog_pending;
static uint64_t dialog_userdata;
static char mount_path[768],selected[32];
struct Handle {int fd,used,write;};
static struct Handle handles[64];
#define HANDLE_BASE 0x145800
static int valid(uint64_t s,uint64_t p,uint64_t z){return p && p<s && z<=s-p;}
static uint32_t u32(const void*p){uint32_t x;memcpy(&x,p,4);return x;}
static uint64_t u64(const void*p){uint64_t x;memcpy(&x,p,8);return x;}
static void put32(void*p,uint32_t x){memcpy(p,&x,4);}
static int text(uint8_t*g,uint64_t s,uint64_t p,char*out,size_t cap){
 if(!valid(s,p,1))return 0;size_t i;for(i=0;i<cap && i<s-p;i++){out[i]=g[p+i];if(!out[i])return 1;}return 0;
}
static int component(const char*p){size_t z=strlen(p);if(!z || z>31 || !strcmp(p,".") || !strcmp(p,".."))return 0;for(;*p;p++)if(!((*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9')||*p=='_'||*p=='-'||*p=='.'))return 0;return 1;}
static uint32_t sd_error(void){return errno==ENOENT?SD(8):errno==EEXIST?SD(7):errno==ENOSPC?SD(10):SD(11);}
static uint64_t kernel_error(void){switch(errno){case ENOENT:return 0x80020002;case EACCES:return 0x8002000d;case EBADF:return 0x80020009;case ENOSPC:return 0x8002001c;case EEXIST:return 0x80020011;default:return 0x80020005;}}
static int mkdir_ok(const char*p){struct stat st;if(!mkdir(p,0777))return 1;return errno==EEXIST && !stat(p,&st) && S_ISDIR(st.st_mode);}
int lift_savedata_set_root(const char*p){int r=-1;pthread_mutex_lock(&mutex);if(p && *p && strlen(p)<sizeof root && !mounted){strcpy(root,p);r=0;}pthread_mutex_unlock(&mutex);return r;}
static int mount_name(uint8_t*g,uint64_t s,uint64_t p){char b[16];return text(g,s,p,b,sizeof b)&&!strcmp(b,"/savedata0");}
/* 1 save namespace (even unmounted/invalid), 0 unrelated, -1 bad pointer. */
static int path(uint8_t*g,uint64_t s,uint64_t p,char*out){
 char b[512];if(!text(g,s,p,b,sizeof b)){errno=EFAULT;return -1;}
 if(strncmp(b,"/savedata0",10) || (b[10] && b[10]!='/'))return 0;
 if(!mounted){errno=ENOENT;return -1;}
 const char*q=b+10;while(*q=='/')q++;
 if(strchr(q,'\\') || strchr(q,':')){errno=EACCES;return -1;}
 char check[512];strcpy(check,q);char *save,*c=strtok_r(check,"/",&save);while(c){if(!strcmp(c,"..")||!strcmp(c,".")){errno=EACCES;return -1;}c=strtok_r(NULL,"/",&save);}
 if(snprintf(out,1024,"%s/%s",mount_path,q)>=1024){errno=ENAMETOOLONG;return -1;}return 1;
}
static uint64_t mount_save(uint8_t*g,uint64_t s,uint64_t in,uint64_t out,int v2){
 if(!initialized)return SD(1);if(!valid(s,in,v2?64:80)||!valid(s,out,64))return SD(0);
 uint32_t user=u32(g+in),mode=u32(g+in+(v2?24:40));uint64_t dp=u64(g+in+(v2?8:16)),blocks=u64(g+in+(v2?16:32));
 char dir[32];if((int32_t)user<0)return SD(17);if(!text(g,s,dp,dir,sizeof dir)||!component(dir))return SD(0);
 if((mode&3)!=1 && (mode&3)!=2)return SD(0);if((mode&4)&&(mode&32))return SD(0);if(mode&~63u)return SD(0);
 if(mounted)return SD(3);if(!*root)return SD(11);
 char parent[640],dest[768];snprintf(parent,sizeof parent,"%s/%u",root,user);snprintf(dest,sizeof dest,"%s/%s",parent,dir);
 struct stat st;int exists=!lstat(dest,&st);if(exists&&!S_ISDIR(st.st_mode))return SD(15);
 if(exists&&(mode&4))return SD(7);if(!exists&&!(mode&(4|32)))return SD(8);
 if(!exists){if(blocks<96||blocks>32768)return SD(0);if(!mkdir_ok(root)||!mkdir_ok(parent))return sd_error();struct statvfs space;if(statvfs(parent,&space))return sd_error();if(blocks*32768ull>(uint64_t)space.f_bavail*space.f_frsize)return SD(10);if(mkdir(dest,0777))return sd_error();}
 strcpy(mount_path,dest);mounted=1;readonly=(mode&1)!=0;memset(g+out,0,64);memcpy(g+out,"/savedata0",11);put32(g+out+28,(!exists&&(mode&32))?1:0);return 0;
}
// Upstream wildcard semantics.
static int match(const char*s,const char*p){while(*s&&*p){if(*p=='%'){do{if(match(s,p+1))return 1;}while(*s++);return 0;}if(*p!='_'&&*s!=*p)return 0;++s;++p;}while(*p=='%')++p;return !*s&&!*p;}
static uint64_t save_call(const char*n,const uint64_t*a,uint8_t*g,uint64_t s){
 uint64_t x=a[5],y=a[4];
 if(EQ("sceSaveDataInitialize")||EQ("sceSaveDataInitialize2")||EQ("sceSaveDataInitialize3")){initialized=1;return 0;}
 if(EQ("sceSaveDataTerminate")){if(mounted)return SD(3);initialized=0;return 0;}
 if(EQ("sceSaveDataMount")||EQ("sceSaveDataMount2"))return mount_save(g,s,x,y,EQ("sceSaveDataMount2"));
 if(!initialized)return SD(1);
 if(EQ("sceSaveDataUmount")){if(!mount_name(g,s,x))return SD(0);if(!mounted)return SD(4);for(int i=0;i<64;i++)if(handles[i].used)return SD(3);mounted=0;return 0;}
 if(EQ("sceSaveDataDirNameSearch")){
  if(!valid(s,x,64)||!valid(s,y,56))return SD(0);uint32_t user=u32(g+x),cap=u32(g+y+16);uint64_t dst=u64(g+y+8),pattern=u64(g+x+16);
  if(cap && !valid(s,dst,(uint64_t)cap*32))return SD(0);
  /* Optional params/infos require metadata not yet supported; fail explicitly. */
  if(u64(g+y+24)||u64(g+y+32)||u32(g+x+24)>0||u32(g+x+28)>1)return SD(0);
  char filter[32]="";if(pattern&&!text(g,s,pattern,filter,sizeof filter))return SD(0);
  char parent[640];snprintf(parent,sizeof parent,"%s/%u",root,user);DIR*d=opendir(parent);if(!d){if(errno!=ENOENT)return sd_error();put32(g+y,0);put32(g+y+20,0);return 0;}
  uint32_t hits=0,set=0;struct dirent*e;while((e=readdir(d))){if(!component(e->d_name))continue;if(*filter && !match(e->d_name,filter))continue;char p[1024];snprintf(p,sizeof p,"%s/%s",parent,e->d_name);struct stat st;if(stat(p,&st)||!S_ISDIR(st.st_mode))continue;if(set<cap){memset(g+dst+32*set,0,32);memcpy(g+dst+32*set,e->d_name,strlen(e->d_name));++set;}++hits;}closedir(d);put32(g+y,hits);put32(g+y+20,set);return 0;
 }
 /* Never report unsupported metadata, backups or cloud work as completed. */
 return SD(11);
}
static uint64_t dialog_call(const char*n,const uint64_t*a,uint8_t*g,uint64_t s){
 uint64_t x=a[5];
 if(EQ("sceSaveDataDialogInitialize")){if(dialog_status)return CD(4);dialog_status=1;return 0;}
 if(EQ("sceSaveDataDialogUpdateStatus") && dialog_pending){dialog_pending=0;dialog_status=3;}
 if(EQ("sceSaveDataDialogGetStatus")||EQ("sceSaveDataDialogUpdateStatus"))return dialog_status;
 if(EQ("sceSaveDataDialogIsReadyToDisplay"))return 1;
 if(EQ("sceSaveDataDialogOpen")){
  if(dialog_status!=1&&dialog_status!=3)return CD(6);if(!valid(s,x,152))return CD(13);
  if(u64(g+x)!=48 || u32(g+x+48)!=152)return CD(10);
  int mode=u32(g+x+52);if(mode<1||mode>5)return CD(10);
  /* No automatic selection/overwrite: user interaction modes are canceled honestly.
   * Progress remains RUNNING until Close; Error and message acknowledgment complete. */
  dialog_mode=mode;dialog_userdata=u64(g+x+112);dialog_result=mode==1?1:0;dialog_button=mode==1?0:1;selected[0]=0;dialog_status=2;dialog_pending=mode!=5;return 0;
 }
 if(EQ("sceSaveDataDialogClose")){if(dialog_status!=2)return CD(11);dialog_result=0;dialog_button=0;dialog_status=3;return 0;}
 if(EQ("sceSaveDataDialogGetResult")){
  if(dialog_status!=3)return CD(5);if(!valid(s,x,72))return CD(13);put32(g+x,dialog_mode);put32(g+x+4,dialog_result);put32(g+x+8,dialog_button);memcpy(g+x+32,&dialog_userdata,8);return 0;
 }
 if(EQ("sceSaveDataDialogTerminate")){if(!dialog_status)return CD(3);dialog_status=0;dialog_pending=0;return 0;}
 if(EQ("sceSaveDataDialogProgressBarInc")||EQ("sceSaveDataDialogProgressBarSetValue")){if(dialog_status!=2)return CD(11);if(dialog_mode!=5)return CD(15);if(x||a[4]>100)return CD(10);return 0;}
 return CD(15);
}
static int dispatch(const char*n,const uint64_t*a,uint8_t*g,uint64_t s,uint64_t*r){
 if(!strncmp(n,"sceSaveDataDialog",17)){*r=dialog_call(n,a,g,s);return 1;}
 if(!strncmp(n,"sceSaveData",11)){*r=save_call(n,a,g,s);return 1;}
 int fios=!strncmp(n,"sceFios",7),kernel=!strncmp(n,"sceKernel",9);if(!fios&&!kernel)return 0;
 uint64_t x=a[5],y=a[4],z=a[3],w=a[2];int index=-1;
 int open_call=EQ("sceKernelOpen")||EQ("sceFiosFHOpenSync");
 if(open_call){char p[1024];int k=path(g,s,fios?z:x,p);if(!k)return 0;if(k<0){*r=fios?(uint64_t)(int64_t)(int32_t)0x80820005:kernel_error();return 1;}
  int flags=0;if(fios){*r=(uint64_t)(int64_t)(int32_t)0x8082000a;return 1;}if(fios){if(!valid(s,y,4)||!valid(s,w,8)){*r=(uint64_t)(int64_t)(int32_t)0x80820006;return 1;}flags=u32(g+w);}else flags=y;
  int native=(flags&3)==2?O_RDWR:(flags&3)==1?O_WRONLY:O_RDONLY;
  if(flags&0x200)native|=O_CREAT;if(flags&0x400)native|=O_TRUNC;if(flags&8)native|=O_APPEND;if(flags&0x800)native|=O_EXCL;
  if(readonly && (native&(O_WRONLY|O_RDWR|O_CREAT|O_TRUNC))){errno=EACCES;*r=kernel_error();return 1;}
  for(int i=0;i<64;i++)if(!handles[i].used){index=i;break;}if(index<0){*r=0x80020018;return 1;}
  int fd=open(p,native,0666);if(fd<0){*r=kernel_error();return 1;}handles[index]=(struct Handle){fd,1,(native&(O_WRONLY|O_RDWR))!=0};*r=HANDLE_BASE+index;if(fios){put32(g+y,*r);*r=0;}return 1;
 }
 uint64_t h=(fios && !(EQ("sceFiosFHSeek")||EQ("sceFiosFHTell")||EQ("sceFiosFHGetSize")))?y:x;
 if(h<HANDLE_BASE||h>=HANDLE_BASE+64)return 0;index=h-HANDLE_BASE;
 struct Handle *v=&handles[index];if(!v->used){errno=EBADF;*r=kernel_error();return 1;}
 if(EQ("sceKernelClose")||EQ("sceFiosFHCloseSync")){int err=0;if(v->write && fsync(v->fd))err=errno;if(close(v->fd)&&!err)err=errno;v->used=0;errno=err;*r=err?kernel_error():0;return 1;}
 if(EQ("sceKernelRead")||EQ("sceKernelWrite")||EQ("sceFiosFHReadSync")||EQ("sceFiosFHWriteSync")||EQ("sceFiosFHPreadSync")||EQ("sceFiosFHPwriteSync")){
  uint64_t buf=fios?z:y,len=fios?w:z;if(len && !valid(s,buf,len)){*r=0x8002000e;return 1;}ssize_t t;
  if(EQ("sceFiosFHPreadSync"))t=pread(v->fd,g+buf,len,a[10]);else if(EQ("sceFiosFHPwriteSync"))t=pwrite(v->fd,g+buf,len,a[10]);else if(EQ("sceKernelWrite")||EQ("sceFiosFHWriteSync"))t=write(v->fd,g+buf,len);else t=read(v->fd,g+buf,len);*r=t<0?kernel_error():(uint64_t)t;return 1;
 }
 if(EQ("sceKernelLseek")||EQ("sceFiosFHSeek")){off_t t=lseek(v->fd,(int64_t)y,z);*r=t<0?kernel_error():(uint64_t)t;return 1;}
 if(EQ("sceFiosFHTell")){off_t t=lseek(v->fd,0,SEEK_CUR);*r=t<0?kernel_error():(uint64_t)t;return 1;}
 if(EQ("sceFiosFHGetSize")){struct stat st;*r=fstat(v->fd,&st)?kernel_error():(uint64_t)st.st_size;return 1;}
 if(EQ("sceKernelFsync")){*r=fsync(v->fd)?kernel_error():0;return 1;}
 *r=0x8002002d;return 1;
}
int lift_savedata_hle(const char*n,const uint64_t*a,uint8_t*g,uint64_t s,uint64_t*r){pthread_mutex_lock(&mutex);int handled=dispatch(n,a,g,s,r);pthread_mutex_unlock(&mutex);return handled;}
