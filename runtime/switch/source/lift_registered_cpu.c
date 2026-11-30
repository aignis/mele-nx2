/* SPDX-License-Identifier: MIT */
#include "lift_registered_cpu.h"
#include <stdio.h>
#include <string.h>
#include <time.h>
#ifdef __SWITCH__
#include <switch.h>
#endif
static unsigned enabled,revision,guard;
static uint64_t frames;
static LrcState state;
static char latest[1024];
static unsigned latest_revision;
static uint64_t latest_ns;
unsigned lift_registered_cpu_enabled(void){return __atomic_load_n(&enabled,__ATOMIC_ACQUIRE);}
void lift_registered_cpu_set(unsigned on){__atomic_store_n(&enabled,!!on,__ATOMIC_RELEASE);__atomic_fetch_add(&revision,1,__ATOMIC_ACQ_REL);}
void lift_registered_cpu_frame(void){if(lift_registered_cpu_enabled())__atomic_fetch_add(&frames,1,__ATOMIC_RELAXED);}
void lift_registered_cpu_format(char *dst,size_t cap){
 if(!dst || !cap)return;
 snprintf(dst,cap,"CPU de hilos registrados: N/D\nCPU ms/frame N/D tiempo/frame N/D");
 if(!lift_registered_cpu_enabled())return;
 if(__atomic_exchange_n(&guard,1,__ATOMIC_ACQUIRE))return;
 struct timespec ts;clock_gettime(CLOCK_MONOTONIC,&ts);uint64_t now=(uint64_t)ts.tv_sec*1000000000ull+ts.tv_nsec;
 if(latest[0] && latest_revision==__atomic_load_n(&revision,__ATOMIC_ACQUIRE) && now>=latest_ns && now-latest_ns<2000000000ull)snprintf(dst,cap,"%s",latest);
 __atomic_store_n(&guard,0,__ATOMIC_RELEASE);
}
void lift_registered_cpu_sample(const uint32_t *handles,const uint64_t *ids,size_t count,uint64_t ns){
#ifdef __SWITCH__
 static unsigned previous_revision;
 unsigned rev=__atomic_load_n(&revision,__ATOMIC_ACQUIRE);
 if(rev!=previous_revision || !lift_registered_cpu_enabled()){
  memset(&state,0,sizeof state);previous_revision=rev;
  if(!__atomic_exchange_n(&guard,1,__ATOMIC_ACQUIRE)){latest[0]=0;__atomic_store_n(&guard,0,__ATOMIC_RELEASE);}
 }
 if(!lift_registered_cpu_enabled() || (state.ns && ns-state.ns<1000000000ull))return;
 uint64_t frame_end=__atomic_load_n(&frames,__ATOMIC_RELAXED);
 LrcRead in[LRC_THREADS];size_t n=0;
 for(size_t i=0;i<count && n<LRC_THREADS;i++){
  if(!handles[i])continue;
  int dup=0;for(size_t j=0;j<n;j++)if(in[j].handle==handles[i] || (ids[i] && in[j].generation==ids[i]))dup=1;
  if(dup)continue;
  LrcRead *q=&in[n++];memset(q,0,sizeof *q);q->handle=handles[i];q->generation=ids[i];
  Handle copy=handles[i];u64 tid=0;Result rc=svcGetThreadId(&tid,copy);
  if(R_SUCCEEDED(rc) && (!tid || tid!=ids[i]))rc=0xffffffffu;
  for(unsigned k=0;k<7;k++)q->rc[k]=R_FAILED(rc)?rc:svcGetInfo(&q->ticks[k],InfoType_ThreadTickCount,copy,k==6?TickCountInfo_Total:k);
  u64 after=0;Result end=svcGetThreadId(&after,copy);
  if(R_FAILED(end) || after!=tid)for(unsigned k=0;k<7;k++)q->rc[k]=end?end:0xffffffffu;
 }
 LrcWindow w=lrc_step(&state,in,n,ns,frame_end);
 double freq=(double)armGetSystemTickFreq();char text[1024],value[128];
 if(w.valid[6] && w.frames && freq>0)snprintf(value,sizeof value,"%.2f ms/frame tiempo/frame %.2f ms",w.ticks[6]*1000.0/freq/w.frames,w.ns/1e6/w.frames);
 else snprintf(value,sizeof value,"N/D tiempo/frame N/D");
 int used=snprintf(text,sizeof text,"CPU de hilos registrados (%u)\nCPU %s\n",w.threads,value);
 for(unsigned k=0;k<6;k++){
  if(w.valid[k] && w.frames && freq>0 && w.ns)snprintf(value,sizeof value,"C%u %.1f%% ",k,w.ticks[k]*1e11/freq/w.ns);
  else snprintf(value,sizeof value,"C%u N/D rc=%08x ",k,w.rc[k]);
  if(used>0 && (size_t)used<sizeof text)used+=snprintf(text+used,sizeof text-(size_t)used,"%s%s",value,k==2?"\n":"");
 }
 if(used>0 && (size_t)used<sizeof text)snprintf(text+used,sizeof text-(size_t)used,"\nwindow_ns=%llu frames=%llu\nCPU incluye HLE, host y spin; esperas aparte",(unsigned long long)w.ns,(unsigned long long)w.frames);
 if(!__atomic_exchange_n(&guard,1,__ATOMIC_ACQUIRE)){snprintf(latest,sizeof latest,"%s",text);latest_revision=rev;latest_ns=ns;__atomic_store_n(&guard,0,__ATOMIC_RELEASE);}
#else
 (void)handles;(void)ids;(void)count;(void)ns;
#endif
}
