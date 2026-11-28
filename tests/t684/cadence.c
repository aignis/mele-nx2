/* Exercise real Audio3d, submit/conversion, mixing and worker with virtual
 * deadlines. Correlate independent source and completion timelines per batch. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include AUDIO_BACKEND_SOURCE
static AudioOutBuffer *queue[8];

static unsigned wr,rd;
void lift_2c0_bind(const char *n,int g){(void)n;(void)g;}
void svcSleepThread(int64_t ns){(void)ns;assert(0 && "unexpected producer stall");}
void me1_yield(void){}
int mutexTryLock(Mutex *m){assert(!m->locked);m->locked=1;return 1;}
void mutexUnlock(Mutex *m){assert(m->locked);m->locked=0;}
Result audoutInitialize(void){return 0;} void audoutExit(void){}
u32 audoutGetSampleRate(void){return 48000;} u32 audoutGetChannelCount(void){return 2;}
int audoutGetPcmFormat(void){return PcmFormat_Int16;}
Result audoutStartAudioOut(void){return 0;} Result audoutStopAudioOut(void){return 0;}
Result threadCreate(Thread *t,void (*f)(void*),void *a,void *s,size_t z,int p,int c){(void)t;(void)f;(void)a;(void)s;(void)z;(void)p;(void)c;return 0;}
Result threadStart(Thread *t){(void)t;return 0;}
Result threadWaitForExit(Thread *t){(void)t;return 0;} void threadClose(Thread *t){(void)t;}

#include "lift_hle_io.h"
#include <inttypes.h>
#include <time.h>
static uint64_t virtual_ns,release_no,productions,period_ns;
static int mode;
static unsigned grain_frames,seen_clock,seen_source,seen_3d;
static _Alignas(8) uint8_t guest[32768];
static uint32_t port,port2;
static AudioDiagReader interval_reader;
static void sink(void *ctx,const char *line);
static uint64_t interval_ms;
static unsigned intervals;
static uint64_t produced[4][3],accepted[17],popped[17],completed[17],previous[17],previous_push[4];
static int linked[4];
int clock_gettime(clockid_t id,struct timespec *t){(void)id;t->tv_sec=virtual_ns/1000000000;t->tv_nsec=virtual_ns%1000000000;return 0;}
static uint32_t call(const char *n,uint64_t x,uint64_t y,uint64_t z,uint64_t w,uint64_t v){
 uint64_t a[38]={0},r=~0ull;a[5]=x;a[4]=y;a[3]=z;a[2]=w;a[10]=v;
 assert(me1_io_hle(n,a,guest,sizeof guest,&r));return r;
}
#define C(n,x,y,z,w,v) call("sceAudio3d" n,x,y,z,w,v)
static void produce(void){
 assert(!C("BedWrite",port,2,0,4096,grain_frames));
 assert(!C("PortAdvance",port,0,0,0,0));
 assert(!C("PortPush",port,1,0,0,0));productions++;
 if(mode==4 && productions%2==0) {
  assert(!C("BedWrite",port2,2,0,4096,grain_frames));
  assert(!C("PortAdvance",port2,0,0,0,0));
  assert(!C("PortPush",port2,1,0,0,0));
 }
}
Result audoutAppendAudioOutBuffer(AudioOutBuffer *b){
 assert(wr-rd<8);for(unsigned i=rd;i<wr;i++)assert(queue[i%8]!=b);
 int16_t *v=b->buffer;for(unsigned i=0;i<2048;i++)assert(v[i]==0 || v[i]==8191 || (mode==4 && v[i]==16382));
 queue[wr++%8]=b;return 0;
}
Result audoutWaitPlayFinish(AudioOutBuffer **b,u32 *n,u64 timeout){
 assert(timeout==50000000ULL && rd<wr);
 release_no++;uint64_t end=release_no*1024*1000000000ULL/48000;
 if(mode==2 && release_no>=128)end+=42666667;
 while(productions*period_ns<=end){virtual_ns=productions*period_ns;produce();}
 virtual_ns=end;
 if(mode==4 && end/1000000>=interval_ms+5000) {
  assert(lift_audio_diag_poll(&interval_reader,end/1000000,sink,NULL)==1);
  for(unsigned p=0;p<2;p++) {
   unsigned slot=linked[p];assert(slot==p+1);
   assert(produced[p][0]==produced[p][1]);
   /* queue_depth=2 retains the final mixed grain; Push is not playback. */
   assert(produced[p][1]-produced[p][2]==grain_frames);
   assert(produced[p][2]==accepted[slot]);
   assert(accepted[slot]>previous[slot]);
   assert(accepted[slot]-previous[slot]==produced[p][2]-previous_push[p]);
   previous[slot]=accepted[slot];previous_push[p]=produced[p][2];
  }
  interval_ms=end/1000000;intervals++;
 }
 *b=queue[rd++%8];*n=1;
 if(end>=47346000000ULL)__atomic_store_n(&stop_requested,1,__ATOMIC_RELEASE);
 return 0;
}
static uint64_t field(const char *line,const char *key){const char *p=strstr(line,key);assert(p);return strtoull(p+strlen(key),NULL,10);}
static void sink(void *ctx,const char *line){
 (void)ctx;
 if(strstr(line,"LIFT_AUDIO_3D_OPEN ")) {
  unsigned p=field(line,"port=");assert(p<4);
  assert(field(line,"buffer_mode=")==2 && field(line,"grain=")==grain_frames);
  linked[p]=(int)strtol(strstr(line,"slot=")+5,NULL,10);
  if(mode==4)assert(linked[p]==(int)p+1);
 }
 if(strstr(line,"LIFT_AUDIO_3D_CLOCK ")) {
  unsigned p=field(line,"port=");unsigned op=strstr(line,"op=bed")?0:strstr(line,"op=advance")?1:2;
  produced[p][op]=field(line,"frames=");
 }
 if(strstr(line,"LIFT_AUDIO_SOURCE ")) {
  unsigned p=field(line,"slot=");accepted[p]=field(line,"accepted=");
  popped[p]=field(line,"popped_frames=");completed[p]=field(line,"played_frames=");
  assert(accepted[p]>=popped[p] && popped[p]>=completed[p]);
  assert(accepted[p]-popped[p]==(uint64_t)lift_audio_ring_count(&ring[p])*256);
  assert(popped[p]-completed[p]==(uint64_t)(__atomic_load_n(&ring[p].read_pos,__ATOMIC_RELAXED)-played[p])*256);
 }
 if(strstr(line,"LIFT_AUDIO_3D_CLOCK "))seen_3d++;
 if(strncmp(line,"LIFT_AUDIO_CLOCK ",17)==0){
  seen_clock++;
  if(mode==3)assert(field(line,"hold=")>0 && field(line,"hold_grains=")>=3 && !field(line,"empty="));
  if(mode==0)assert(field(line,"empty=")==0);
  if(mode==1)assert(field(line,"empty=")>0 && field(line,"empty_active=")==0);
  if(mode==2)assert(field(line,"late_2period=")>0 && field(line,"q_max=")>=8 && !field(line,"empty="));
 }
 if(strncmp(line,"LIFT_AUDIO_SOURCE ",18)==0){seen_source++;assert(!field(line,"full_retries=") && !field(line,"mutex_retries=") && !field(line,"active="));}
 if(strstr(line,"_CLOCK ") || strstr(line,"_SOURCE ") || strstr(line,"_3D_OPEN "))puts(line);
}
static unsigned expected_mode,open_records;
static void open_sink(void *ctx,const char *line) {
 (void)ctx;
 if(!strstr(line,"LIFT_AUDIO_3D_OPEN "))return;
 assert(field(line,"port=")==0 && field(line,"buffer_mode=")==expected_mode);
 assert(field(line,"grain=")==grain_frames && field(line,"depth=")==2);
 assert(field(line,"opens=")==expected_mode+1);
 assert(strstr(line,"audioout_handle=-1 slot=-1"));open_records++;puts(line);
}
int main(int argc,char **argv){
 assert(argc==2);mode=atoi(argv[1]);assert(mode>=0 && mode<=4);
 period_ns=mode==1?22632887:mode==3?16000000:21333333;
 grain_frames=mode==3?768:1024;
 assert(lift_audio_open());assert(!C("Initialize",0,0,0,0,0));
 assert(!C("GetDefaultOpenParameters",256,0,0,0,0));uint32_t grain=grain_frames;memcpy(guest+264,&grain,4);
 if(mode==4)assert((call("sceAudioOutOpen",255,0,0,1024,48000)&0xffffu)==0);
 if(mode==4) {
  AudioDiagReader config_reader={0};
  for(unsigned i=0;i<3;i++) {
   uint64_t size=16+8*i;memcpy(guest+256,&size,8);expected_mode=i;
   assert(!C("PortOpen",255,256,512,0,0));memcpy(&port,guest+512,4);
   assert(lift_audio_diag_final(&config_reader,0,open_sink,NULL)==1);
   assert(!C("PortClose",port,0,0,0,0));
  }
  assert(open_records==3);
 }
 assert(!C("PortOpen",255,256,512,0,0));memcpy(&port,guest+512,4);
 if(mode==4){assert(!C("PortOpen",255,256,512,0,0));memcpy(&port2,guest+512,4);}
 for(unsigned i=0;i<2048;i++){int16_t v=8192;memcpy(guest+4096+2*i,&v,2);}
 audio_worker(NULL);
 AudioDiagSnapshot stats;lift_audio_diag_snapshot(&stats);
 if(mode==0 || mode==2)assert(!stats.backend[AB_UNDERRUN] && !stats.backend[AB_ZERO_FRAMES]);
 else if(mode==1) {
  assert(stats.backend[AB_UNDERRUN]>0 && stats.backend[AB_ZERO_FRAMES]>100000 && stats.backend[AB_ZERO_FRAMES]<160000);
  uint64_t accepted=stats.port[0].count[AD_ACCEPTED];assert(accepted>2100000 && accepted<2160000);
 }
 if(mode==3)assert(stats.backend[AB_ZERO_FRAMES]==1024 && !stats.backend[AB_UNDERRUN]);
 AudioDiagReader reader={0};assert(lift_audio_diag_final(&reader,virtual_ns/1000000,sink,NULL)==1);
 if(mode==4){assert(intervals>=9);assert(seen_clock==intervals+1 && seen_source==2*(intervals+1) && seen_3d==6*(intervals+1));}
 else assert(seen_clock==1 && seen_source==1 && seen_3d==3);
 printf("T684_REAL_AUDIO3D_VIRTUAL_CADENCE_PASS mode=%d duration_ns=%"PRIu64" calls=%"PRIu64" underruns=%"PRIu64" zeros=%"PRIu64,mode,virtual_ns,productions,stats.backend[AB_UNDERRUN],stats.backend[AB_ZERO_FRAMES]);putchar(10);
 if(mode==4){assert(!C("PortClose",port2,0,0,0,0));}assert(!C("PortClose",port,0,0,0,0));assert(!C("Terminate",0,0,0,0,0));lift_audio_test_shutdown();return 0;
}
