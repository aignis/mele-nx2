/* SPDX-License-Identifier: MIT */
#ifndef LIFT_REGISTERED_CPU_H
#define LIFT_REGISTERED_CPU_H
#include <stdint.h>
#include <stddef.h>
#define LRC_CORES 6
#define LRC_THREADS 64
/* Index 6 is ThreadTickCount Total; Result values are retained per query. */
typedef struct { uint32_t handle; uint64_t generation; uint64_t ticks[7]; uint32_t rc[7]; } LrcRead;
typedef struct { LrcRead prev[LRC_THREADS]; size_t count; uint64_t ns,frames; } LrcState;
typedef struct { uint64_t ticks[7],ns,frames; unsigned valid[7],threads; uint32_t rc[7]; } LrcWindow;
static inline LrcWindow lrc_step(LrcState *s,const LrcRead *in,size_t count,uint64_t ns,uint64_t frames) {
 LrcWindow w={0};w.ns=ns>=s->ns?ns-s->ns:0;w.frames=frames>=s->frames?frames-s->frames:0;
 unsigned base=s->ns && ns>s->ns && frames>=s->frames && count;
 for(unsigned k=0;k<7;k++)w.valid[k]=base;
 LrcRead next[LRC_THREADS];size_t n=0;
 for(size_t i=0;i<count && n<LRC_THREADS;i++) {
  if(!in[i].handle)continue;
  int duplicate=0;for(size_t j=0;j<n;j++)if(next[j].handle==in[i].handle || (in[i].generation && next[j].generation==in[i].generation))duplicate=1;
  if(duplicate)continue;
  next[n++]=in[i];const LrcRead *prev=NULL;
  for(size_t j=0;j<s->count;j++)if(s->prev[j].handle==in[i].handle && s->prev[j].generation==in[i].generation && in[i].generation)prev=&s->prev[j];
  for(unsigned k=0;k<7;k++) {
   if(in[i].rc[k])w.rc[k]=in[i].rc[k];
   if(!prev || in[i].rc[k] || prev->rc[k] || in[i].ticks[k]<prev->ticks[k])w.valid[k]=0;
   else w.ticks[k]+=in[i].ticks[k]-prev->ticks[k];
  }
 }
 if(n!=s->count)for(unsigned k=0;k<7;k++)w.valid[k]=0;
 for(size_t i=0;i<n;i++){s->prev[i]=next[i];}
 s->count=n;s->ns=ns;s->frames=frames;w.threads=(unsigned)n;
 return w;
}
void lift_registered_cpu_set(unsigned on);
unsigned lift_registered_cpu_enabled(void);
void lift_registered_cpu_frame(void);
void lift_registered_cpu_sample(const uint32_t *handles,const uint64_t *ids,size_t count,uint64_t ns);
void lift_registered_cpu_format(char *dst,size_t cap);
#endif
