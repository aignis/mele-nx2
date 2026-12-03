/* SPDX-License-Identifier: MIT
 * Private synchronous recorder sink, independent of bridge/backend locks.
 * Caller stabilizes borrowed bytes for the call. Nothing is retained by pointer.
 * Lock order: bridge/backend -> sink (rank 90); sink never calls outward.
 * Epoch rejects late hooks after close/reopen; zero epoch means disabled.
 */
#ifndef LIFT_FRAME_SINK_H
#define LIFT_FRAME_SINK_H
#include "lift_frame_v2.h"
#include "lift_sync.h"
typedef struct {uint64_t submit,ticket;uint32_t queue;int bound,done;} Fv2Submission;
typedef struct {LiftMutex lock;Fv2Writer writer;uint64_t epoch;int active;size_t count;Fv2Submission submits[1024];} Fv2Sink;
#define FV2_SINK_INIT { .lock=LIFT_MUTEX_INITIALIZER(90) }
static int fvs_open(Fv2Sink *s,const char *path,const unsigned char *f4,const unsigned char *backend){
 lift_mutex_lock(&s->lock);if(s->active){lift_mutex_unlock(&s->lock);return -1;}
 int rc=fv2_open(&s->writer,path,f4,backend,FV2_DIRECT);if(rc)fv2_close(&s->writer,0);else{s->active=1;s->count=0;if(!++s->epoch)++s->epoch;}
 lift_mutex_unlock(&s->lock);return rc;
}
static uint64_t fvs_epoch(Fv2Sink *s){lift_mutex_lock(&s->lock);uint64_t e=s->active?s->epoch:0;lift_mutex_unlock(&s->lock);return e;}
static int fvs_bad(Fv2Sink *s){s->writer.failed=1;return -1;}
static Fv2Submission *fvs_find(Fv2Sink *s,uint64_t id){for(size_t i=0;i<s->count;++i)if(s->submits[i].submit==id)return &s->submits[i];return NULL;}
static int fvs_submit(Fv2Sink *s,uint64_t epoch,uint64_t thread,uint64_t id,const LiftVcSpan *d,uint32_t nd,const LiftVcSpan *c,uint32_t nc){
 lift_mutex_lock(&s->lock);int rc=0;
 if(!s->active||!epoch||epoch!=s->epoch)goto out;
 if(!thread||!id||!nd||nd!=nc||nd>256||!d||!c||s->count==1024||fvs_find(s,id)){rc=fvs_bad(s);goto out;}
 unsigned char pairs[8+16*256];fv2_put(pairs,nd,8);
 for(uint32_t i=0;i<nd;++i){
  if(!d[i].guest_addr||!d[i].words||!d[i].dwords||d[i].dwords>0xfffff||c[i].dwords>0xfffff||(c[i].dwords&&(!c[i].guest_addr||!c[i].words))||(!c[i].dwords&&(c[i].guest_addr||c[i].words))){rc=fvs_bad(s);goto out;}
  uint64_t di=fv2_blob(&s->writer,thread,id,2*i,d[i].guest_addr,d[i].words,(size_t)d[i].dwords*4);
  uint64_t ci=c[i].dwords?fv2_blob(&s->writer,thread,id,2*i+1,c[i].guest_addr,c[i].words,(size_t)c[i].dwords*4):0;
  if(!di||(c[i].dwords&&!ci)){rc=fvs_bad(s);goto out;}
  fv2_put(pairs+8+16*i,di,8);fv2_put(pairs+16+16*i,ci,8);
 }
 {uint64_t dep=s->writer.seq;rc=fv2_event(&s->writer,FV2_SUBMIT,thread,id,0,0,&dep,1,pairs,8+16*nd);}
 if(!rc){s->submits[s->count++]=(Fv2Submission){.submit=id};++s->writer.submits;}
 out:lift_mutex_unlock(&s->lock);return rc;
}
static int fvs_bind(Fv2Sink *s,uint64_t epoch,uint64_t id,uint32_t queue,uint64_t ticket){
 lift_mutex_lock(&s->lock);int rc=0;if(!s->active||!epoch||epoch!=s->epoch)goto out;
 Fv2Submission *p=fvs_find(s,id);if(!p||p->bound||!ticket){rc=fvs_bad(s);goto out;}
 for(size_t i=0;i<s->count;++i)if(s->submits[i].bound&&s->submits[i].queue==queue&&s->submits[i].ticket==ticket){rc=fvs_bad(s);goto out;}
 p->bound=1;p->queue=queue;p->ticket=ticket;
 out:lift_mutex_unlock(&s->lock);return rc;
}
static Fv2Submission *fvs_ticket(Fv2Sink *s,uint32_t queue,uint64_t ticket){for(size_t i=0;i<s->count;++i)if(s->submits[i].bound&&s->submits[i].queue==queue&&s->submits[i].ticket==ticket)return &s->submits[i];return NULL;}
static int fvs_read(Fv2Sink *s,uint64_t epoch,uint64_t thread,uint32_t queue,uint64_t ticket,uint64_t site,uint64_t packet,uint64_t va,const void *bytes,size_t n){
 lift_mutex_lock(&s->lock);int rc=0;if(!s->active||!epoch||epoch!=s->epoch)goto out;
 Fv2Submission *p=fvs_ticket(s,queue,ticket);if(!p||p->done||!site||!thread){rc=fvs_bad(s);goto out;}
 uint64_t id=fv2_blob(&s->writer,thread,p->submit,0,va,bytes,n);if(!id){rc=-1;goto out;}
 unsigned char read[32];fv2_put(read,site,8);fv2_put(read+8,packet,8);fv2_put(read+16,1,8);fv2_put(read+24,id,8);
 uint64_t dep=s->writer.seq;rc=fv2_event(&s->writer,FV2_READ_VERSION,thread,p->submit,queue,0,&dep,1,read,sizeof read);
 out:lift_mutex_unlock(&s->lock);return rc;
}
static int fvs_done(Fv2Sink *s,uint64_t epoch,uint64_t thread,uint32_t queue,uint64_t ticket,uint64_t timeline){
 lift_mutex_lock(&s->lock);int rc=0;if(!s->active||!epoch||epoch!=s->epoch)goto out;
 Fv2Submission *p=fvs_ticket(s,queue,ticket);if(!p||p->done||!thread){rc=fvs_bad(s);goto out;}
 unsigned char done[24];fv2_put(done,ticket,8);fv2_put(done+8,timeline,8);fv2_put(done+16,0,8);
 uint64_t dep=s->writer.seq;rc=fv2_event(&s->writer,FV2_CP_DONE,thread,p->submit,queue,0,dep?&dep:NULL,dep?1:0,done,sizeof done);if(!rc)p->done=1;
 out:lift_mutex_unlock(&s->lock);return rc;
}
static int fvs_close(Fv2Sink *s,uint64_t thread,int failed){
 lift_mutex_lock(&s->lock);if(!s->active){lift_mutex_unlock(&s->lock);return -1;}
 for(size_t i=0;i<s->count;++i)if(s->submits[i].bound&&!s->submits[i].done)failed=1;
 if(failed)s->writer.failed=1;s->writer.thread=thread;s->active=0;int rc=fv2_close(&s->writer,0);lift_mutex_unlock(&s->lock);return rc;
}
#endif
