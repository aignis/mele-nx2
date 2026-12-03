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
typedef unsigned long long U;
static U now_ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (U)t.tv_sec*1000000000+t.tv_nsec;}
static double now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;}
struct ev {int fd,tid; void *map; U tail;};
static int memfd; static U get(U a,int n){U v=0;if(pread(memfd,&v,n,a)!=n)return ~0ULL;return v;}
/* Double read rejects observed mutation; no claim of an atomic runtime snapshot. */
static void tasks(int pid,const char *phase){char path[128],buf[4096];snprintf(path,sizeof(path),"/proc/%d/task",pid);DIR*d=opendir(path);if(!d)return;struct dirent*de;while((de=readdir(d))){int tid=atoi(de->d_name);if(!tid)continue;snprintf(path,sizeof(path),"/proc/%d/task/%d/stat",pid,tid);FILE*f=fopen(path,"r");if(!f)continue;if(fgets(buf,sizeof(buf),f)){char *r=strrchr(buf,')');if(r){char *save,*tok=strtok_r(r+2," ",&save);int field=3;while(tok&&field<22){tok=strtok_r(NULL," ",&save);field++;}if(tok)printf("{\"task_snapshot\":\"%s\",\"tid\":%d,\"start_ticks\":%llu,\"time\":%llu}\n",phase,tid,strtoull(tok,NULL,10),now_ns());}}fclose(f);}closedir(d);}
static void snapshot(U base,const char *phase){for(int i=0;i<48;i++){U s=base+i*263744ULL+1472;int off[]={0,8,48,56,112};U a[5],b[5];int ok=1;for(int j=0;j<5;j++)a[j]=get(s+off[j],j==3?4:8);U tid1=a[4]&&a[4]!=~0ULL?get(a[4]+208,4):~0ULL;for(int j=0;j<5;j++){b[j]=get(s+off[j],j==3?4:8);if(a[j]!=b[j]||a[j]==~0ULL)ok=0;}U tid2=b[4]&&b[4]!=~0ULL?get(b[4]+208,4):~0ULL;if(tid1!=tid2||tid1==~0ULL||tid1==0||tid1>2147483647ULL)ok=0;printf("{\"snapshot\":\"%s\",\"slot\":%d,\"stable\":%s,\"fn\":%llu,\"arg\":%llu,\"generation\":%llu,\"state\":%llu,\"pthread\":%llu,\"tid\":%llu}\n",phase,i,ok?"true":"false",a[0],a[1],a[2],a[3],a[4],tid1);}}
static void copyring(void *dst,char *ring,U pos,int n,U size){for(int i=0;i<n;i++)((char*)dst)[i]=ring[(pos+i)%size];}
static int decode(char *b,int len,U *hits,U *lost){struct perf_event_header h; if(len<8)return -1;memcpy(&h,b,8);if(h.size!=len)return -1;if(h.type==PERF_RECORD_SAMPLE){if(h.size!=112)return -1;U ip,ts,abi,regs[9];unsigned pp,tt;memcpy(&ip,b+8,8);memcpy(&pp,b+16,4);memcpy(&tt,b+20,4);memcpy(&ts,b+24,8);memcpy(&abi,b+32,8);memcpy(regs,b+40,72);if(abi!=2)return -1;
printf("{\"hit\":%llu,\"pid\":%u,\"tid\":%u,\"time\":%llu,\"ip\":%llu,\"abi\":%llu,\"registers\":{",++*hits,pp,tt,ts,ip,abi);int ids[]={0,19,20,21,23,24,26,28,30};for(int r=0;r<9;r++)printf("%s\"x%d\":%llu",r?",":"",ids[r],regs[r]);puts("}}");}else if(h.type==PERF_RECORD_LOST){if(h.size<24)return -1;U l;memcpy(&l,b+16,8);*lost+=l;}return 0;}
int main(int ac,char**av){if(ac==4&&!strcmp(av[1],"--snapshot-file")){memfd=open(av[2],O_RDONLY);if(memfd<0)return 2;snapshot(strtoull(av[3],NULL,0),"before");close(memfd);return 0;}if(ac==2&&!strcmp(av[1],"--decode")){U hits=0,lost=0;char b[4096];struct perf_event_header h;size_t got;while((got=fread(&h,1,8,stdin))){if(got!=8||h.size<8||h.size>4096)return 5;memcpy(b,&h,8);if(fread(b+8,1,h.size-8,stdin)!=(size_t)h.size-8||decode(b,h.size,&hits,&lost))return 5;if(hits>=1000)break;}printf("{\"hits\":%llu,\"lost\":%llu}\n",hits,lost);return 0;}if(ac!=5){fprintf(stderr,"usage: capture PID SECONDS PC BASE\n");return 2;}int pid=atoi(av[1]),seconds=atoi(av[2]);U pc=strtoull(av[3],0,0),base=strtoull(av[4],0,0);if(pid<=0||seconds<1||seconds>5||!pc)return 2;char path[128];sprintf(path,"/proc/%d/mem",pid);memfd=open(path,O_RDONLY);if(memfd<0){perror("mem");return 2;}sprintf(path,"/proc/%d/task",pid);DIR*d=opendir(path);if(!d){perror("task");return 2;}struct dirent*de;struct ev es[128];long pagesz=sysconf(_SC_PAGESIZE);int n=0;int tids[128],nt=0;while((de=readdir(d))){int t=atoi(de->d_name);if(t){if(nt==128){fprintf(stderr,"thread limit\n");return 2;}tids[nt++]=t;}}closedir(d);
for(int i=0;i<nt;i++){struct perf_event_attr a={0};a.size=sizeof(a);a.type=PERF_TYPE_BREAKPOINT;a.bp_type=HW_BREAKPOINT_X;a.bp_addr=pc;a.bp_len=4;a.sample_period=1;a.sample_type=PERF_SAMPLE_IP|PERF_SAMPLE_TID|PERF_SAMPLE_TIME|PERF_SAMPLE_REGS_USER;a.sample_regs_user=(1ULL<<0)|(1ULL<<19)|(1ULL<<20)|(1ULL<<21)|(1ULL<<23)|(1ULL<<24)|(1ULL<<26)|(1ULL<<28)|(1ULL<<30);a.disabled=1;a.exclude_kernel=1;a.exclude_hv=1;a.inherit=0;a.use_clockid=1;a.clockid=CLOCK_MONOTONIC;a.wakeup_events=1;int fd=syscall(__NR_perf_event_open,&a,tids[i],-1,-1,0);if(fd<0){printf("{\"error\":\"perf_open\",\"tid\":%d,\"errno\":%d}\n",tids[i],errno);return 3;}void*m=mmap(0,pagesz*9,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0);if(m==MAP_FAILED){perror("mmap");return 4;}es[n++]=(struct ev){fd,tids[i],m,0};}
printf("{\"armed_threads\":%d,\"pc\":%llu}\n",n,pc);
tasks(pid,"before");snapshot(base,"before");
fflush(stdout);for(int i=0;i<n;i++)ioctl(es[i].fd,PERF_EVENT_IOC_ENABLE,0);double begin=now(),end=begin+seconds;U hits=0,lost=0;int cut=0;
while(now()<end&&!cut){for(int i=0;i<n;i++){struct perf_event_mmap_page*m=es[i].map;U head=__atomic_load_n(&m->data_head,__ATOMIC_ACQUIRE);char*ring=(char*)m+m->data_offset;U size=m->data_size;if(head-es[i].tail>size){fprintf(stderr,"ring overrun\n");return 5;}while(es[i].tail<head&&!cut){struct perf_event_header h;copyring(&h,ring,es[i].tail,sizeof(h),size);if(h.size<8||h.size>4096||h.size>size||h.size>head-es[i].tail)return 5;char b[4096];copyring(b,ring,es[i].tail,h.size,size);if(decode(b,h.size,&hits,&lost))return 5;if(hits>=1000){cut=1;for(int e=0;e<n;e++)ioctl(es[e].fd,PERF_EVENT_IOC_DISABLE,0);}es[i].tail+=h.size;}__atomic_store_n(&m->data_tail,es[i].tail,__ATOMIC_RELEASE);}fflush(stdout);usleep(10000);}
for(int i=0;i<n;i++){ioctl(es[i].fd,PERF_EVENT_IOC_DISABLE,0);}
U pending=0;for(int i=0;i<n;i++){struct perf_event_mmap_page*m=es[i].map;pending+=__atomic_load_n(&m->data_head,__ATOMIC_ACQUIRE)-es[i].tail;}printf("{\"pending_bytes\":%llu,\"hit_cap\":%s}\n",pending,cut?"true":"false");tasks(pid,"after");snapshot(base,"after");for(int i=0;i<n;i++){ioctl(es[i].fd,PERF_EVENT_IOC_DISABLE,0);munmap(es[i].map,pagesz*9);close(es[i].fd);}printf("{\"complete\":true,\"seconds\":%d,\"hits\":%llu,\"lost\":%llu}\n",seconds,hits,lost);close(memfd);return 0;}
