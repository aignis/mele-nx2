/* Included once by the opt-in host main observer. Each metric record has a try-only writer gate. */
#ifndef ME1_OWNER_AUDIO_METRICS_H
#define ME1_OWNER_AUDIO_METRICS_H
struct OwnerAudioMetric {
 uint64_t seq,handle,opens,valid,frames,rate,channels,bytes;
 uint64_t started,completed,errors,drains,batches,inflight,submitted_frames;
 uint64_t first_begin,last_begin,first_end,last_end,service_sum,service_max,gap_min,gap_max,gaps[7],last_result;
};
static struct OwnerAudioMetric owner_audio[16];
static unsigned owner_audio_writer[16];
static uint64_t owner_audio_dropped;
static int owner_audio_take(unsigned i){if(__atomic_exchange_n(&owner_audio_writer[i],1,__ATOMIC_ACQUIRE)){__atomic_add_fetch(&owner_audio_dropped,1,__ATOMIC_RELAXED);return 0;}return 1;}
static void owner_audio_release(unsigned i){__atomic_store_n(&owner_audio_writer[i],0,__ATOMIC_RELEASE);}
#define OA_GET(p,f) __atomic_load_n(&(p)->f,__ATOMIC_RELAXED)
#define OA_SET(p,f,v) __atomic_store_n(&(p)->f,(uint64_t)(v),__ATOMIC_RELAXED)
static unsigned owner_audio_id(uint64_t handle){return (handle>>32)==0 && (handle&0x20000000u) && (handle&0xffffu)<16?(unsigned)(handle&0xffffu):16;}
static void owner_audio_write(struct OwnerAudioMetric *p,int end){__atomic_add_fetch(&p->seq,1,end?__ATOMIC_RELEASE:__ATOMIC_ACQ_REL);}
uint64_t me1_owner_audio_begin(const char *name,const uint64_t *a){
 int saved_errno=errno;uint64_t now=lift_wait_clock_ns(0);unsigned i=owner_audio_id(a[5]);
 if(!strcmp(name,"sceAudioOutOutput") && i<16 && owner_audio_take(i)){struct OwnerAudioMetric *p=&owner_audio[i];owner_audio_write(p,0);OA_SET(p,started,OA_GET(p,started)+1);OA_SET(p,inflight,OA_GET(p,inflight)+1);if(!OA_GET(p,first_begin))OA_SET(p,first_begin,now);OA_SET(p,last_begin,now);owner_audio_write(p,1);owner_audio_release(i);}
 errno=saved_errno;return now;
}
void me1_owner_audio_end(const char *name,const uint64_t *a,uint64_t result,uint64_t begin){
 int saved_errno=errno;uint64_t now=lift_wait_clock_ns(0);unsigned i=owner_audio_id(a[5]);
 if(!strcmp(name,"sceAudioOutOpen") && (i=owner_audio_id(result))<16 && owner_audio_take(i)){
  struct OwnerAudioMetric *p=&owner_audio[i];owner_audio_write(p,0);OA_SET(p,handle,result);OA_SET(p,opens,OA_GET(p,opens)+1);OA_SET(p,started,0);OA_SET(p,completed,0);OA_SET(p,errors,0);OA_SET(p,drains,0);OA_SET(p,batches,0);OA_SET(p,inflight,0);OA_SET(p,submitted_frames,0);OA_SET(p,first_begin,0);OA_SET(p,last_begin,0);OA_SET(p,first_end,0);OA_SET(p,last_end,0);OA_SET(p,service_sum,0);OA_SET(p,service_max,0);OA_SET(p,gap_min,0);OA_SET(p,gap_max,0);OA_SET(p,last_result,0);for(unsigned j=0;j<7;j++)__atomic_store_n(&p->gaps[j],0,__ATOMIC_RELAXED);OA_SET(p,valid,1);OA_SET(p,frames,(uint32_t)a[2]);OA_SET(p,rate,(uint32_t)a[10]);unsigned fmt=(unsigned)a[11]&255;OA_SET(p,channels,fmt==0||fmt==3?1:fmt==1||fmt==4?2:8);OA_SET(p,bytes,fmt==3||fmt==4||fmt==5||fmt==7?4:2);owner_audio_write(p,1);owner_audio_release(i);
 }else if(!strcmp(name,"sceAudioOutOutput") && i<16 && owner_audio_take(i)){
  struct OwnerAudioMetric *p=&owner_audio[i];owner_audio_write(p,0);OA_SET(p,completed,OA_GET(p,completed)+1);OA_SET(p,inflight,OA_GET(p,inflight)?OA_GET(p,inflight)-1:0);OA_SET(p,last_result,result);uint64_t service=now>=begin?now-begin:0;OA_SET(p,service_sum,OA_GET(p,service_sum)+service);if(service>OA_GET(p,service_max))OA_SET(p,service_max,service);
  if(result>=0x80000000ull)OA_SET(p,errors,OA_GET(p,errors)+1);else if(!a[4])OA_SET(p,drains,OA_GET(p,drains)+1);else OA_SET(p,submitted_frames,OA_GET(p,submitted_frames)+OA_GET(p,frames));
  uint64_t last=OA_GET(p,last_end);if(last && now>=last){uint64_t gap=now-last;static const uint64_t bounds[6]={1000000,4000000,8000000,16000000,32000000,100000000};unsigned k=0;while(k<6 && gap>=bounds[k])++k;__atomic_add_fetch(&p->gaps[k],1,__ATOMIC_RELAXED);if(OA_GET(p,completed)==2 || gap<OA_GET(p,gap_min))OA_SET(p,gap_min,gap);if(gap>OA_GET(p,gap_max))OA_SET(p,gap_max,gap);}if(!OA_GET(p,first_end))OA_SET(p,first_end,now);OA_SET(p,last_end,now);owner_audio_write(p,1);owner_audio_release(i);
 }else if(!strcmp(name,"sceAudioOutClose") && i<16 && owner_audio_take(i)){struct OwnerAudioMetric *p=&owner_audio[i];owner_audio_write(p,0);OA_SET(p,valid,0);owner_audio_write(p,1);owner_audio_release(i);}
 /* Multi-output is intentionally not interpreted as scalar output: ME1 uses Output.
  * Unexpected batches are explicit, so no frames/cadence are inferred from them. */
 else if(!strcmp(name,"sceAudioOutOutputs") && owner_audio_take(0)){struct OwnerAudioMetric *p=&owner_audio[0];owner_audio_write(p,0);OA_SET(p,batches,OA_GET(p,batches)+1);owner_audio_write(p,1);owner_audio_release(0);}
 errno=saved_errno;
}
static void owner_audio_dump(uint64_t stamp){
 dprintf(1,"OWNER_AUDIO_DROPPED mono_ns=%llu count=%llu\n",(unsigned long long)stamp,(unsigned long long)__atomic_load_n(&owner_audio_dropped,__ATOMIC_RELAXED));
 for(unsigned i=0;i<16;i++){
  struct OwnerAudioMetric *p=&owner_audio[i];uint64_t a=__atomic_load_n(&p->seq,__ATOMIC_ACQUIRE);if(a&1){dprintf(1,"OWNER_AUDIO mono_ns=%llu port_index=%u coherent=0 reason=record_busy\n",(unsigned long long)stamp,i);continue;}if(!OA_GET(p,opens) && !OA_GET(p,batches))continue;
  struct OwnerAudioMetric x;x.seq=OA_GET(p,seq);x.handle=OA_GET(p,handle);x.opens=OA_GET(p,opens);x.valid=OA_GET(p,valid);x.frames=OA_GET(p,frames);x.rate=OA_GET(p,rate);x.channels=OA_GET(p,channels);x.bytes=OA_GET(p,bytes);x.started=OA_GET(p,started);x.completed=OA_GET(p,completed);x.errors=OA_GET(p,errors);x.drains=OA_GET(p,drains);x.batches=OA_GET(p,batches);x.inflight=OA_GET(p,inflight);x.submitted_frames=OA_GET(p,submitted_frames);x.first_begin=OA_GET(p,first_begin);x.last_begin=OA_GET(p,last_begin);x.first_end=OA_GET(p,first_end);x.last_end=OA_GET(p,last_end);x.service_sum=OA_GET(p,service_sum);x.service_max=OA_GET(p,service_max);x.gap_min=OA_GET(p,gap_min);x.gap_max=OA_GET(p,gap_max);x.last_result=OA_GET(p,last_result);for(unsigned j=0;j<7;j++)x.gaps[j]=__atomic_load_n(&p->gaps[j],__ATOMIC_RELAXED);uint64_t z=__atomic_load_n(&p->seq,__ATOMIC_ACQUIRE);if(a!=z){dprintf(1,"OWNER_AUDIO mono_ns=%llu port_index=%u coherent=0 reason=record_changed\n",(unsigned long long)stamp,i);continue;}
  dprintf(1,"OWNER_AUDIO mono_ns=%llu port_index=%u coherent=1 seq=%llu handle=0x%llx opens=%llu valid=%llu frames=%llu rate=%llu channels=%llu sample_bytes=%llu started=%llu completed=%llu errors=%llu drains=%llu batches=%llu inflight=%llu submitted_frames=%llu first_begin_ns=%llu last_begin_ns=%llu first_end_ns=%llu last_end_ns=%llu service_sum_ns=%llu service_max_ns=%llu gap_min_ns=%llu gap_max_ns=%llu gaps_lt1_lt4_lt8_lt16_lt32_lt100_ge100_ms=%llu,%llu,%llu,%llu,%llu,%llu,%llu last_result=0x%llx atomic_snapshot=0\n",(unsigned long long)stamp,i,(unsigned long long)z,(unsigned long long)x.handle,(unsigned long long)x.opens,(unsigned long long)x.valid,(unsigned long long)x.frames,(unsigned long long)x.rate,(unsigned long long)x.channels,(unsigned long long)x.bytes,(unsigned long long)x.started,(unsigned long long)x.completed,(unsigned long long)x.errors,(unsigned long long)x.drains,(unsigned long long)x.batches,(unsigned long long)x.inflight,(unsigned long long)x.submitted_frames,(unsigned long long)x.first_begin,(unsigned long long)x.last_begin,(unsigned long long)x.first_end,(unsigned long long)x.last_end,(unsigned long long)x.service_sum,(unsigned long long)x.service_max,(unsigned long long)x.gap_min,(unsigned long long)x.gap_max,(unsigned long long)x.gaps[0],(unsigned long long)x.gaps[1],(unsigned long long)x.gaps[2],(unsigned long long)x.gaps[3],(unsigned long long)x.gaps[4],(unsigned long long)x.gaps[5],(unsigned long long)x.gaps[6],(unsigned long long)x.last_result);
 }
}
#undef OA_GET
#undef OA_SET
#endif
