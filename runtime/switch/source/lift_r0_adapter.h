/* SPDX-License-Identifier: MIT
 * T2552 adapter: caller quiesces API/CP at install/remove. No backend calls.
 * Pointer identity is scoped by source/ticket/epoch; pointers never dereferenced
 * after callbacks. Unknown IB addresses/routes fail closed, never become VA=0.
 */
#ifndef LIFT_R0_ADAPTER_H
#define LIFT_R0_ADAPTER_H
#include "../../../renderer/base133/layers/01/t2552_consume_hooks.h"
typedef struct {uint64_t submit,va;size_t bytes;uint32_t route;unsigned char hash[32];const void *root,*task,*source;uint64_t ticket;int bound;} R0Root;
typedef struct {const void *source,*task;uint64_t ticket;} R0Task;
static struct {LiftMutex lock;int enabled;uint64_t epoch;size_t nr,nt,ns;R0Root roots[2048];R0Task tasks[2048];const void *sources[128];} r0={.lock=LIFT_MUTEX_INITIALIZER(89)};
static _Thread_local uint64_t r0_admission;
static _Thread_local const void *r0_current_task,*r0_current_source;
static void r0_fail(void){lift_mutex_lock(&frame_sink.lock);if(frame_sink.active)frame_sink.writer.failed=1;lift_mutex_unlock(&frame_sink.lock);}
int lift_r0_enabled(void){return __atomic_load_n(&r0.enabled,__ATOMIC_ACQUIRE);}
static void r0_start(uint64_t e){lift_mutex_lock(&r0.lock);r0.epoch=e;r0.nr=r0.nt=r0.ns=0;r0_admission=0;r0_current_task=r0_current_source=NULL;__atomic_store_n(&r0.enabled,1,__ATOMIC_RELEASE);lift_mutex_unlock(&r0.lock);}
static void r0_stop(void){__atomic_store_n(&r0.enabled,0,__ATOMIC_RELEASE);lift_mutex_lock(&r0.lock);r0.epoch=0;lift_mutex_unlock(&r0.lock);}
static int r0_expect(uint64_t submit,const LiftVcSpan *d,uint32_t nd,const LiftVcSpan *c,uint32_t nc){
 lift_mutex_lock(&r0.lock);int rc=0;
 for(uint32_t i=0;i<nd+nc;++i){const LiftVcSpan *p=i<nd?d+i:c+i-nd;if(!p->dwords)continue;if(r0.nr==2048){r0_fail();rc=-1;break;}R0Root *v=&r0.roots[r0.nr++];memset(v,0,sizeof(*v));v->submit=submit;v->va=p->guest_addr;v->bytes=(size_t)p->dwords*4;v->route=i<nd?0:1;fv2_sha(p->words,v->bytes,v->hash);}
 r0_admission=submit;lift_mutex_unlock(&r0.lock);return rc;
}
static uint32_t r0_queue(const void *source){for(size_t i=0;i<r0.ns;++i)if(r0.sources[i]==source)return (uint32_t)i+1;if(!source||r0.ns==128)return 0;r0.sources[r0.ns++]=source;return (uint32_t)r0.ns;}
void lift_r0_event(uint32_t kind,const void *source,uint64_t ticket,const void *key,const uint32_t *words,size_t count,uint64_t va,uint32_t route){
 if(!lift_r0_enabled())return;lift_mutex_lock(&r0.lock);if(!r0.epoch)goto out;
 uint64_t e=r0.epoch;uint32_t q=0;
 if(count>SIZE_MAX/4){r0_fail();goto out;}
 if(kind==R0_ADMIT){
  if(!count&&!words&&!key&&!va)goto out;
  if(!r0_admission||!key||key!=words||!words||!count||route>1){r0_fail();goto out;}unsigned char hash[32];fv2_sha(words,count*4,hash);int found=0;
  for(size_t i=0;i<r0.nr;++i){R0Root *r=&r0.roots[i];if(!r->root&&r->submit==r0_admission&&r->va==va&&r->route==route&&r->bytes==count*4&&!memcmp(hash,r->hash,32)){r->root=key;found=1;break;}}
  if(!found)r0_fail();goto out;
 }
 q=r0_queue(source);if(!q){r0_fail();goto out;}
 if(kind==R0_BIND){
  if(!key||!ticket){r0_fail();goto out;}R0Task *t=NULL;for(size_t i=0;i<r0.nt;++i)if(r0.tasks[i].source==source&&r0.tasks[i].task==key&&r0.tasks[i].ticket==ticket)t=&r0.tasks[i];
  if(!t){if(r0.nt==2048){r0_fail();goto out;}t=&r0.tasks[r0.nt++];*t=(R0Task){source,key,ticket};}
  if(!count)goto out;
  R0Root *root=NULL;for(size_t i=0;i<r0.nr;++i)if(!r0.roots[i].bound&&r0.roots[i].root==words&&r0.roots[i].bytes==count*4&&r0.roots[i].route==route){root=&r0.roots[i];break;}
  if(!root){r0_fail();goto out;}root->bound=1;root->task=key;root->source=source;root->ticket=ticket;
  lift_mutex_lock(&frame_sink.lock);Fv2Submission *p=fvs_find(&frame_sink,root->submit);int bound=p&&p->bound;int same=bound&&p->queue==q&&p->ticket==ticket;lift_mutex_unlock(&frame_sink.lock);
  if((bound&&!same)||(!bound&&fvs_bind(&frame_sink,e,root->submit,q,ticket)))r0_fail();goto out;
 }
 if(kind==R0_ENTER){int found=0;for(size_t i=0;i<r0.nt;++i)if(r0.tasks[i].source==source&&r0.tasks[i].task==key)found=1;if(!found||r0_current_task){r0_fail();goto out;}r0_current_task=key;r0_current_source=source;goto out;}
 if(kind==R0_LEAVE){if(r0_current_task!=key||r0_current_source!=source)r0_fail();r0_current_task=r0_current_source=NULL;goto out;}
 if(kind==R0_READ_VERSION){
  if(!r0_current_task||r0_current_source!=source||!words||!count){r0_fail();goto out;}uint64_t current=0;for(size_t i=r0.nt;i;--i)if(r0.tasks[i-1].source==source&&r0.tasks[i-1].task==r0_current_task){current=r0.tasks[i-1].ticket;break;}
  uint64_t submit=0;lift_mutex_lock(&frame_sink.lock);Fv2Submission *p=fvs_ticket(&frame_sink,q,current);if(p&&!p->done)submit=p->submit;lift_mutex_unlock(&frame_sink.lock);
  uintptr_t a=(uintptr_t)words;R0Root *root=NULL;
  for(size_t i=0;i<r0.nr;++i){R0Root *r=&r0.roots[i];uintptr_t b=(uintptr_t)r->root;if(r->bound&&r->submit==submit&&r->task==r0_current_task&&r->source==source&&r->ticket==current&&r->route==route&&a>=b&&count*4<=r->bytes&&a-b<=r->bytes-count*4){root=r;break;}}
  if(!root){r0_fail();goto out;}
  if(fvs_read(&frame_sink,e,frame_thread(),q,current,route+1,(a-(uintptr_t)root->root)/4,root->va+(a-(uintptr_t)root->root),words,count*4))r0_fail();goto out;
 }
 if(kind==R0_CP_DONE){if(fvs_done(&frame_sink,e,frame_thread(),q,ticket,0))r0_fail();goto out;}
 r0_fail();
 out:lift_mutex_unlock(&r0.lock);
}
#endif
