#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <stdint.h>
#include <unistd.h>
#include <fcntl.h>
static void* (*gp)(const unsigned char*);
static void scan(void){FILE*f=fopen("/proc/self/maps","r");char line[1024];int fd=open("/proc/self/mem",O_RDONLY);while(fgets(line,sizeof(line),f)){unsigned long a,b;char perm[8];if(sscanf(line,"%lx-%lx %7s",&a,&b,perm)!=3||perm[0]!='r'||perm[1]!='w'||b-a>128*1024*1024)continue;unsigned char*buf=malloc(b-a);if(!buf)continue;ssize_t n=pread(fd,buf,b-a,a);for(ssize_t i=0;i+40<n;i+=4){uint32_t*q=(void*)(buf+i);if(q[0]==2880&&q[1]==1620&&q[2]==399)fprintf(stderr,"HEADER %lx %u %u %u %u %u %u %u\n",a+i,q[0],q[1],q[2],q[3],q[4],q[5],q[6]);}free(buf);}close(fd);fclose(f);}
static void (*gi)(unsigned,int*);
static void (*sub)(unsigned,int,int,int,int,int,unsigned,unsigned,const void*);
void subwrap(unsigned t,int l,int x,int y,int w,int h,unsigned f,unsigned ty,const void*d){static int count;if(w==2880&&h==1620&&f==0x80e1&&ty==0x8367&&d){int row=0,align=0,pbo=0;gi(0x0cf2,&row);gi(0x0cf5,&align);gi(0x88ef,&pbo);fprintf(stderr,"LAYOUT_CHECK %d %d %d\n",row,align,pbo);if(pbo||(row&&row!=w))_exit(9);if(count<3){fprintf(stderr,"LAYOUT %d %d %d\n",row,align,pbo);scan();}const unsigned char*b=d;unsigned long hash=14695981039346656037UL;for(int i=0;i<w*h*4;i++)hash=(hash^b[i])*1099511628211UL;int xs[]={1072,1040,1062,1030};fprintf(stderr,"SAMPLE %d %016lx",++count,hash);for(int i=0;i<4;i++){const unsigned char*q=b+(112*w+xs[i])*4;fprintf(stderr," %u,%u,%u,%u",q[2],q[1],q[0],q[3]);}fprintf(stderr,"\n");fflush(stderr);if(count==2){const char*path=getenv("T92_RGB");if(!path)_exit(11);FILE*out=fopen(path,"wb");if(!out||fwrite(d,1,(size_t)w*h*4,out)!=(size_t)w*h*4)_exit(12);fclose(out);}if(count==3)_exit(0);}sub(t,l,x,y,w,h,f,ty,d);}
void *getp(const unsigned char*n){void*v=gp(n);if(!strcmp((const char*)n,"glGetIntegerv"))gi=v;if(!strcmp((const char*)n,"glTexSubImage2D")){sub=v;return subwrap;}return v;}
void *dlsym(void *h,const char *n){static void*(*real)(void*,const char*);if(!real)real=dlvsym(RTLD_NEXT,"dlsym","GLIBC_2.2.5");void *v=real(h,n);if(!strcmp(n,"glXGetProcAddressARB")){gp=v;return getp;}return v;}
