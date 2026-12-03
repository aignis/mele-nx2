#define _GNU_SOURCE
#include <linux/perf_event.h>
#include <linux/hw_breakpoint.h>
#include <sys/syscall.h>
#include <sys/mman.h>
#include <sys/ioctl.h>
#include <unistd.h>
#include <fcntl.h>
#include <dirent.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <errno.h>
typedef uint64_t U;
struct ev {int fd,tid; void *map; U tail;};
static int memfd; static U get(U a,int n){U v=0;if(pread(memfd,&v,n,a)!=n)return ~0ULL;return v;}
static void copyring(void *dst,char *ring,U pos,int n,U size){for(int i=0;i<n;i++)((char*)dst)[i]=ring[(pos+i)%size];}
int main(int ac,char**av){int pid=atoi(av[1]),seconds=atoi(av[2]);U pc=strtoull(av[3],0,0),base=strtoull(av[4],0,0);char path[128];sprintf(path,"/proc/%d/mem",pid);memfd=open(path,O_RDONLY);if(memfd<0){perror("mem");return 2;}sprintf(path,"/proc/%d/task",pid);DIR*d=opendir(path);struct dirent*de;struct ev es[128];long pagesz=sysconf(_SC_PAGESIZE);int n=0;int tids[128],nt=0;while((de=readdir(d))){int t=atoi(de->d_name);if(t)tids[nt++]=t;}closedir(d);
for(int i=0;i<nt;i++){struct perf_event_attr a={0};a.size=sizeof(a);a.type=PERF_TYPE_BREAKPOINT;a.bp_type=HW_BREAKPOINT_X;a.bp_addr=pc;a.bp_len=4;a.sample_period=1;a.sample_type=PERF_SAMPLE_IP|PERF_SAMPLE_TID|PERF_SAMPLE_TIME|PERF_SAMPLE_REGS_USER;a.sample_regs_user=(1ULL<<23)|(1ULL<<24)|(1ULL<<26)|(1ULL<<28)|(1ULL<<30);a.disabled=1;a.exclude_kernel=1;a.exclude_hv=1;a.inherit=0;a.wakeup_events=1;int fd=syscall(__NR_perf_event_open,&a,tids[i],-1,-1,0);if(fd<0){printf("{\"error\":\"perf_open\",\"tid\":%d,\"errno\":%d}\n",tids[i],errno);return 3;}void*m=mmap(0,pagesz*9,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(m==MAP_FAILED){perror("mmap");return 4;}es[n++]=(struct ev){fd,tids[i],m,0};}
printf("{\"armed_threads\":%d,\"pc\":%llu}\n",n,pc);
for(int i=0;i<48;i++){U s=0x1216f6f0ULL+i*263744ULL+1472;U fn=get(s,8),arg=get(s+8,8),state=get(s+56,4),pt=get(s+112,8);if(state&&state!=~0ULL&&pt){printf("{\"slot\":%d,\"fn\":%llu,\"arg\":%llu,\"state\":%llu,\"pthread\":%llu,\"tid_matches\":[",i,fn,arg,state,pt);int z=0;for(int off=0;off<1024;off+=4){U v=get(pt+off,4);for(int j=0;j<nt;j++)if(v==(U)tids[j]){printf("%s[%d,%d]",z++?",":"",off,tids[j]);}}puts("]}");}}
fflush(stdout);for(int i=0;i<n;i++)ioctl(es[i].fd,PERF_EVENT_IOC_ENABLE,0);time_t end=time(0)+seconds;U hits=0,lost=0;
while(time(0)<end){for(int i=0;i<n;i++){struct perf_event_mmap_page*m=es[i].map;U head=__atomic_load_n(&m->data_head,__ATOMIC_ACQUIRE);char*ring=(char*)m+m->data_offset;U size=m->data_size;while(es[i].tail<head){struct perf_event_header h;copyring(&h,ring,es[i].tail,sizeof(h),size);if(h.size<8||h.size>4096)return 5;char b[4096];copyring(b,ring,es[i].tail,h.size,size);if(h.type==PERF_RECORD_SAMPLE){U ip,ts,abi,regs[5];unsigned pp,tt;memcpy(&ip,b+8,8);memcpy(&pp,b+16,4);memcpy(&tt,b+20,4);memcpy(&ts,b+24,8);memcpy(&abi,b+32,8);memcpy(regs,b+40,40);U vt=get(regs[3]+regs[1],8),gate=get(regs[3]+0x2747780ULL,1),ret=get(regs[3]+regs[2],8);printf("{\"hit\":%llu,\"tid\":%u,\"time\":%llu,\"ip\":%llu,\"abi\":%llu,\"mode\":%llu,\"receiver\":%llu,\"guest_sp\":%llu,\"base\":%llu,\"lr\":%llu,\"vtable_observed_later\":%llu,\"gate_observed_later\":%llu,\"guest_return_observed_later\":%llu}\n",++hits,tt,ts,ip,abi,regs[0]&0xffffffff,regs[1],regs[2],regs[3],regs[4],vt,gate,ret);}else if(h.type==PERF_RECORD_LOST){U l;memcpy(&l,b+16,8);lost+=l;}es[i].tail+=h.size;}__atomic_store_n(&m->data_tail,es[i].tail,__ATOMIC_RELEASE);}fflush(stdout);usleep(10000);}
for(int i=0;i<n;i++){ioctl(es[i].fd,PERF_EVENT_IOC_DISABLE,0);munmap(es[i].map,pagesz*9);close(es[i].fd);}printf("{\"complete\":true,\"seconds\":%d,\"hits\":%llu,\"lost\":%llu}\n",seconds,hits,lost);return 0;}
