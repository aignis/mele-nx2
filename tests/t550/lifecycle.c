/* SPDX-License-Identifier: GPL-2.0-or-later */
#define main original_hle_regression
#include "../e2_audio/test_hle.c"
#undef main
static unsigned events_seen, summaries, overflow_seen;
static char events_text[65536];
static void sink(void *ctx,const char *s) {
 (void)ctx;
 if(!strncmp(s,"LIFT_AUDIO_EVENT ",17)){events_seen++;assert(strlen(events_text)+strlen(s)+2<sizeof events_text);strcat(events_text,s);strcat(events_text,"\n");}
 if(!strncmp(s,"LIFT_AUDIO_EVENTS ",18)){summaries++;if(strstr(s,"overwritten=8 "))overflow_seen++;}
}
static uint64_t observed(const char *name,uint8_t *mem,uint64_t x,uint64_t y,uint64_t z) {
 uint64_t a[38]={0};a[5]=x;a[4]=y;a[3]=z;
 uint64_t ret=call(name,mem,x,y,z,0,0,0);
 lift_audio_diag_lifecycle(name,0x123450,a,ret);return ret;
}
int main(void) {
 uint8_t mem[65536]={0};AudioDiagReader reader={0};
 me1_io_reset();assert(observed("sceAudioOutInit",mem,0,0,0)==0);
 uint64_t h=call("sceAudioOutOpen",mem,0,0,0,256,48000,1);
 int32_t v=16384;memcpy(mem+256,&v,4);
 assert(observed("sceAudioOutSetVolume",mem,h,1,256)==0);
 for(unsigned i=0;i<512;i++)((int16_t *)(void *)(mem+4096))[i]=1000;
 assert(call("sceAudioOutOutput",mem,h,4096,0,0,0,0)==256);
 assert(converted[0]==500 && converted[1]==1000);
 /* Identical state calls increment counters but do not fill the history. */
 assert(observed("sceAudioOutSetVolume",mem,h,1,256)==0);
 uint64_t a[38]={0};a[5]=0xfedcba9876543210ULL;
 lift_audio_import_record(lift_audio_import_index("sceAudio3dInitialize"),0x8002004e);
 lift_audio_diag_lifecycle("sceAudio3dInitialize",0xabcdef,a,0x8002004e);
 assert(lift_audio_diag_poll(&reader,0,sink,NULL)==1 && events_seen==3);
 assert(strstr(events_text,"site=0xabcdef reserved_or_handle=0xfedcba9876543210"));
 assert(strstr(events_text,"result=0x000000008002004e"));assert(strstr(events_text,"event_us="));
 assert(strstr(events_text,"mask=0x1 volume_ptr=0x100 result=0x0000000000000000 slot=0 effective=16384,32768"));
 assert(!lift_audio_diag_poll(&reader,1,sink,NULL));
 assert(lift_audio_diag_poll(&reader,1000,sink,NULL)==1 && events_seen==3);
 v=-100;memcpy(mem+256,&v,4);assert(!observed("sceAudioOutSetVolume",mem,h,3,256));
 v=40000;memcpy(mem+256,&v,4);assert(!observed("sceAudioOutSetVolume",mem,h,1,256));
 assert(observed("sceAudioOutSetVolume",mem,h,3,65535)==ME1_AUDIO_ERROR_INVALID_POINTER);
 assert(!observed("sceAudioOutClose",mem,h,0,0));
 assert(observed("sceAudioOutClose",mem,h,0,0)==ME1_AUDIO_ERROR_NOT_OPENED);
 assert(lift_audio_diag_final(&reader,1001,sink,NULL)==1);
 assert(strstr(events_text,"effective=0,0,32768"));assert(strstr(events_text,"effective=32768,0,32768"));
 AudioDiagSnapshot stats;lift_audio_diag_snapshot(&stats);
 assert(stats.port[AUDIO_DIAG_OTHER].count[AD_INIT]==1);
 assert(stats.port[0].count[AD_CLOSE]==2 && stats.port[0].count[AD_SETVOLUME]==5);
 /* Bounded overflow is explicit; each reader has an independent cursor. */
 for(unsigned i=0;i<40;i++){a[5]=i;lift_audio_diag_lifecycle("sceAudio3dInitialize",1,a,i);}
 assert(lift_audio_diag_final(&reader,1002,sink,NULL)==1);
 assert(events_seen==40 && summaries==4 && overflow_seen==1);
 puts("T550_ARGUMENTS_RETURNS_VOLUME_CADENCE_OVERFLOW_PASS");
}
