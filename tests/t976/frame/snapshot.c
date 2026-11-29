#define _GNU_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>
#include <dirent.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include <errno.h>
static unsigned long long ns(clockid_t id){struct timespec t;if(clock_gettime(id,&t))exit(2);return (unsigned long long)t.tv_sec*1000000000+t.tv_nsec;}
static void copy(const char *src,const char *dst,FILE *meta){
 unsigned long long before=ns(CLOCK_MONOTONIC);int error=0;
 FILE *in=fopen(src,"r"),*out=0;
 if(!in)error=errno;
 else {out=fopen(dst,"wx");if(!out)error=errno;else {char b[8192];size_t n;while((n=fread(b,1,sizeof b,in)))if(fwrite(b,1,n,out)!=n){error=errno?errno:EIO;break;}if(ferror(in))error=EIO;if(fclose(out))error=EIO;}fclose(in);}
 fprintf(meta,"%llu %llu %d %s\n",before,ns(CLOCK_MONOTONIC),error,src);
}
int main(int argc,char **argv){
 if(argc!=3)return 2;
 char *end;long pid=strtol(argv[1],&end,10);if(*end||pid<=1)return 2;
 if(mkdir(argv[2],0700))return 3;
 char p[1024],q[1024];snprintf(q,sizeof q,"%s/acquisition.txt",argv[2]);FILE *m=fopen(q,"wx");if(!m)return 4;
 unsigned long long begin=ns(CLOCK_MONOTONIC),cpu=ns(CLOCK_PROCESS_CPUTIME_ID);
 const char *process[]={"stat","status"};for(int i=0;i<2;i++){snprintf(p,sizeof p,"/proc/%ld/%s",pid,process[i]);snprintf(q,sizeof q,"%s/process.%s",argv[2],process[i]);copy(p,q,m);}
 snprintf(p,sizeof p,"/proc/%ld/task",pid);DIR *d=opendir(p);if(!d)return 5;struct dirent *e;
 while((e=readdir(d))) {if(e->d_name[0]<'0'||e->d_name[0]>'9')continue;
  const char *files[]={"stat","status","sched"};for(int i=0;i<3;i++){snprintf(p,sizeof p,"/proc/%ld/task/%s/%s",pid,e->d_name,files[i]);snprintf(q,sizeof q,"%s/thread-%s.%s",argv[2],e->d_name,files[i]);copy(p,q,m);}
 }closedir(d);
 for(int c=0;c<8;c++){snprintf(p,sizeof p,"/sys/devices/system/cpu/cpu%d/cpufreq/scaling_cur_freq",c);snprintf(q,sizeof q,"%s/cpu%d.freq",argv[2],c);copy(p,q,m);}
 fprintf(m,"SUMMARY begin_ns=%llu end_ns=%llu observer_cpu_ns=%llu clk_tck=%ld\n",begin,ns(CLOCK_MONOTONIC),ns(CLOCK_PROCESS_CPUTIME_ID)-cpu,sysconf(_SC_CLK_TCK));
 return fclose(m)?6:0;
}
