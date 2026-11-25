/* T38 pending patterns, reusing the original bounded worker lifecycle. */
typedef struct {uint64_t lo,hi;} Pair;
#if defined(__aarch64__)
extern void t38_store_q(unsigned char*,uint64_t),t38_store_byte(unsigned char*,uint64_t);
extern Pair t38_load_q(unsigned char*);
#else
/* Host model uses aligned scalar cells; ARM/Switch executes the unaligned vector lowerings. */
static void t38_store_q(unsigned char*p,uint64_t v){__atomic_store_n((uint64_t*)(void*)(p+32),v,__ATOMIC_RELEASE);__atomic_store_n((uint64_t*)(void*)(p+40),v,__ATOMIC_RELEASE);}
static Pair t38_load_q(unsigned char*p){return (Pair){__atomic_load_n((uint64_t*)(void*)(p+32),__ATOMIC_ACQUIRE),__atomic_load_n((uint64_t*)(void*)(p+40),__ATOMIC_ACQUIRE)};}
static void t38_store_byte(unsigned char*p,uint64_t v){__atomic_store_n(p+48,(unsigned char)v,__ATOMIC_RELEASE);}
#endif
void t38_b3_reset(void),t38_b3_write(unsigned,uint32_t);
uint32_t t38_b3_flag(unsigned),t38_b3_first(void);
uint64_t t38_b3_whole(unsigned),t38_b3_bad(void);
static int pending_setup(int phase){
 if(phase!=2)return 0;
#if defined(__aarch64__)
 uint64_t key=0x1000;unsigned bucket=(key^(key>>12))&4095;
 uint64_t *entry=(uint64_t*)(void*)(recomp_indirect_cache+32*bucket);
 entry[2]=UINT64_MAX-1;b2_publish(key,(uintptr_t)target_a);
 if(entry[2]!=UINT64_MAX-1 || entry[0] || entry[1] || b2_read(key))return -30;
 memset(recomp_indirect_cache,0,131072);
#endif
 return 0;
}
static void pending(Worker*w){
 State*s=w->s;uint64_t polls=0,last=0,lastclock[2]={0,0};
 if(s->phase==2){
  uint64_t a=0x1000,b=a+1;while(((a^(a>>12))&4095)!=((b^(b>>12))&4095))b++;
  lift_quota_left=w->role==2?1:0x7fffffffu;
  while(keep(w,&polls)){
   unsigned k=(w->result.iterations+w->role)&1;
   if(w->role<2)b2_publish(k?b:a,(uintptr_t)(k?target_b:target_a));
   else {uint64_t v=b2_read(k?b:a);
#ifdef MC_INJECT_B2
    if(v)v^=1;
#endif
    if(!v)w->result.misses++;else{w->result.hits++;if(w->role==2 || v!=(k?0x2222:0x1111)){witness(w,2,k?0x2222:0x1111,v,k?b:a);w->result.bad++;}}
   }
   w->result.iterations++;
  }
  if(w->role==2 && lift_quota_left!=1){witness(w,5,1,lift_quota_left,0);w->result.bad++;}
  return;
 }
 for(uint32_t seq=1;keep(w,&polls);seq++){
  if(s->phase==0){
   if(w->role==0){t38_store_q(s->indexed,seq);t38_store_q(s->indexed+128,seq);}
   else{
    if(atomic_load_explicit(&s->done,memory_order_acquire))break;
    Pair flag=t38_load_q(s->indexed+128),data=t38_load_q(s->indexed);
    if(flag.lo&&flag.hi){w->result.samples++;if(flag.lo!=last){w->result.hits++;last=flag.lo;}
#ifdef MC_INJECT_MP
     data.lo=flag.lo-1;
#endif
     if(data.lo<flag.lo || data.hi<flag.hi){witness(w,1,flag.lo,data.lo,flag.hi);w->result.mp_bad++;}}
   }
  }else if(s->phase==5){
   if(w->role==0)t38_b3_write(5,seq);
   else{uint64_t label=t38_b3_whole(0),a=t38_b3_whole(1),b=t38_b3_whole(2);
    if(label&&a&&b){w->result.samples++;if((uint32_t)(label>>32)!=(uint32_t)~label){witness(w,3,(uint32_t)~label,label,seq);w->result.bad++;}
     if(a<lastclock[0] || b<lastclock[1]){witness(w,6,lastclock[0],a,b);w->result.bad++;}lastclock[0]=a;lastclock[1]=b;}
   }
  }else{
   if(w->role==0){
    while(__atomic_load_n(&s->ack[0],__ATOMIC_ACQUIRE)!=seq-1)if(!keep(w,&polls))return;
    __atomic_store_n(&s->payload,seq,__ATOMIC_RELAXED);
    if(s->phase==1)t38_store_byte(s->indexed,seq);else t38_b3_write((unsigned)s->phase,seq);
   }else{
    while((s->phase==1?__atomic_load_n(s->indexed+48,__ATOMIC_ACQUIRE):t38_b3_flag((unsigned)s->phase))!=(s->phase==1?(uint8_t)seq:seq))if(!keep(w,&polls))return;
    w->result.samples++;uint64_t value=__atomic_load_n(&s->payload,__ATOMIC_RELAXED);
    if(value!=seq){witness(w,4,seq,value,s->phase);w->result.mp_bad++;}
    if(s->phase==4 && t38_b3_first()!=seq){witness(w,7,seq,t38_b3_first(),0);w->result.bad++;}
    __atomic_store_n(&s->ack[0],seq,__ATOMIC_RELEASE);
   }
  }
  w->result.iterations=seq;
 }
}
