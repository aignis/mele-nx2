/* SPDX-License-Identifier: MIT */
#include "lift_calibration.h"
#include <string.h>
void lift_cal_start(LiftCalCapture *s,int enabled){memset(s,0,sizeof *s);atomic_flag_clear(&s->busy);atomic_store(&s->key,UINT64_MAX);atomic_store(&s->tail,UINT32_MAX);atomic_store(&s->enabled,!!enabled);}
void lift_cal_note(LiftCalCapture *s,const LiftCalEvent *e){
 if(!atomic_load_explicit(&s->enabled,memory_order_relaxed))return;
 uint64_t key=e->buttons;for(unsigned i=0;i<4;i++)key|=(uint64_t)e->axes[i]<<(32+8*i);
 unsigned tail=e->axes[4]|((unsigned)e->axes[5]<<8)|((unsigned)e->connected<<16);
 if(atomic_load_explicit(&s->key,memory_order_relaxed)==key && atomic_load_explicit(&s->tail,memory_order_relaxed)==tail)return;
 if(atomic_flag_test_and_set_explicit(&s->busy,memory_order_acquire)){atomic_fetch_add(&s->dropped,1);return;}
 unsigned n=atomic_load_explicit(&s->count,memory_order_relaxed);
 if(n && e->us<s->events[n-1].us){atomic_fetch_add(&s->dropped,1);}
 else if(n==LIFT_CAL_EVENTS){atomic_fetch_add(&s->dropped,1);atomic_store(&s->enabled,0);}
 else {s->events[n]=*e;atomic_store_explicit(&s->count,n+1,memory_order_relaxed);atomic_store(&s->key,key);atomic_store(&s->tail,tail);}
 atomic_flag_clear_explicit(&s->busy,memory_order_release);
}
int lift_cal_copy(LiftCalCapture *s,LiftCalEvent *events,unsigned *count,unsigned *dropped){
 if(atomic_flag_test_and_set_explicit(&s->busy,memory_order_acquire))return 0;
 *count=atomic_load(&s->count);*dropped=atomic_load(&s->dropped);memcpy(events,s->events,*count*sizeof *events);
 atomic_flag_clear_explicit(&s->busy,memory_order_release);return 1;
}
/* All reads, including reflected name/class validation, use one bounded reader.
 * UObject/FName header shape is a candidate until Class metaclass self-reference
 * and the object's complete Outer/name path are consistent in THIS snapshot. */
typedef struct { LiftCalRead read;void *arg;const LiftCalLayout *l;LiftCalWitness *w; } Reader;
static int get(Reader *r,uint64_t a,void *dst,size_t n){
 if(!a || a>=r->l->arena_size || n>r->l->arena_size-a || r->w->reads==LIFT_CAL_READS || n>LIFT_CAL_BYTES-r->w->bytes)return 0;
 r->w->reads++;r->w->bytes+=(unsigned)n;return r->read(r->arg,a,dst,n);
}
static int q(Reader *r,uint64_t a,uint64_t *v){return get(r,a,v,8);}
static int name(Reader *r,uint64_t obj,char *out,size_t cap){
 uint32_t id=0,number=0;uint64_t chunk=0;unsigned char flags=0;
 if(obj>r->l->arena_size-0x60 || !get(r,obj+0x50,&id,4)||!get(r,obj+0x54,&number,4)||number)return 0;
 if(!q(r,r->l->names+8ull*(id>>29),&chunk) || !chunk || chunk>=r->l->arena_size || (id&0x1fffffffu)>r->l->arena_size-chunk)return 0;
 uint64_t entry=chunk+(id&0x1fffffffu);
 if(entry>r->l->arena_size-12 || !get(r,entry+3,&flags,1))return 0;unsigned width=(flags&0x40)?2:1;
 for(unsigned i=0;i+1<cap;i++) {uint16_t c=0;if(!get(r,entry+12+(uint64_t)i*width,&c,width) || c>127)return 0;if(c && (c<32 || c==34 || c==92))return 0;out[i]=(char)c;if(!c)return i>0;}
 return 0;
}
static int typed(Reader *r,uint64_t obj,char *type){
 uint64_t cls=0,meta=0,self=0;char metaname[32],selfname[32];
 if(!obj || obj>r->l->arena_size-0x60 || !q(r,obj+0x58,&cls) || !cls || cls>r->l->arena_size-0x60 || !q(r,cls+0x58,&meta) || !meta || meta>r->l->arena_size-0x60 || !q(r,meta+0x58,&self) || self!=meta)return 0;
 if(!name(r,meta,metaname,sizeof metaname)||strcmp(metaname,"Class"))return 0;
 if(!name(r,cls,type,96)||!name(r,self,selfname,sizeof selfname)||strcmp(selfname,"Class"))return 0;
 return 1;
}
LiftCalWitness lift_cal_witness(LiftCalRead fn,void *arg,const LiftCalLayout *l){
 LiftCalWitness w={0};Reader r={fn,arg,l,&w};strcpy(w.reason,"layout_or_read_invalid");
 if(!fn || !l || l->arena_size<0x100 || l->arena_size>UINT32_MAX || l->image_size<64 || l->image_size>=l->arena_size || !l->names || l->names>l->image_size-64 || l->world_slot>l->image_size-8 || l->engine_slot>l->image_size-8)return w;
 if(!q(&r,l->world_slot,&w.world)||!q(&r,l->engine_slot,&w.engine)||!w.world||!w.engine)return w;
 if(!typed(&r,w.world,w.world_type)||!typed(&r,w.engine,w.engine_type)||!name(&r,w.world,w.world_name,sizeof w.world_name))return w;
 /* Typed identity, deliberately NOT scene/save readiness. Full restoration needs
  * reflected save/map/controller/pawn/transform validation after calibration. */
 uint64_t again_world=0,again_engine=0;
 if(!q(&r,l->world_slot,&again_world)||!q(&r,l->engine_slot,&again_engine)||again_world!=w.world||again_engine!=w.engine){strcpy(w.reason,"changed_during_snapshot");return w;}
 w.valid=1;strcpy(w.reason,"typed_identity_only_not_scene_ready");return w;
}
