#include "lift_2c0.h"
/* SPDX-License-Identifier: GPL-2.0-or-later
 * Downmix matrix adapted from shadPS4 sdl_audio_out.cpp:402-420 (GPL-2.0-or-later). */
#include "lift_audio_sw2.h"
#include "lift_audio_core.h"
#include "lift_audio_diag.h"
#include <switch.h>
#include <malloc.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define DEVICE_BUFFERS 4u
#define DEVICE_BYTES 4096u
#define GRAINS_PER_BUFFER (DEVICE_BYTES / (LIFT_AUDIO_SAMPLES * sizeof(int16_t)))
#define AUDIO_WAIT_NS 50000000ULL
static LiftAudioRing ring;
static AudioOutBuffer device[DEVICE_BUFFERS];
static uint32_t ticket[DEVICE_BUFFERS], played;
static unsigned char ticket_valid[DEVICE_BUFFERS];
static Thread worker;
static Mutex producer_mutex;
static int worker_live;
/* state: 0 not attempted; 1 running; -1 unavailable; 2 starting */
static int state, stop_requested;
static uint64_t underruns;
static uint32_t drain_requests;
extern void me1_yield(void);
extern int me1_wait_concurrent(void) __attribute__((weak));
static void pause_producer(void) {
    if (me1_wait_concurrent && me1_wait_concurrent()) svcSleepThread(1000000);
    else { me1_yield(); svcSleepThread(100000); }
}
static int active(void) {return __atomic_load_n(&state,__ATOMIC_ACQUIRE)==1;}
static void report_rc(const char *what,Result rc){
 static const char *const sites[]={"initialize","start","thread_create","thread_start","initial_append","wait","append","stop"};
 unsigned site=0;while(site<8 && strcmp(what,sites[site]))site++;
 lift_audio_diag_error(site+1,rc);
}
static void audio_worker(void *arg) {
    lift_2c0_bind("audio",0);
    (void)arg;
    for(unsigned i=0;i<2;i++) {
        memset(device[i].buffer,0,DEVICE_BYTES); ticket[i]=0;
        Result rc=audoutAppendAudioOutBuffer(&device[i]);
        if(R_FAILED(rc)){report_rc("initial_append",rc);goto failed;}
        lift_audio_diag_backend(AB_APPEND,1);lift_audio_diag_backend(AB_INITIAL_ZERO_FRAMES,1024);
        lift_audio_diag_backend(AB_DEVICE_SAMPLES,DEVICE_BYTES/sizeof(int16_t));
    }
    int buffering=1;
    lift_audio_diag_backend(AB_REBUFFER,1);
    while(!__atomic_load_n(&stop_requested,__ATOMIC_ACQUIRE)) {
        AudioOutBuffer *released=NULL; u32 count=0;
        Result rc=audoutWaitPlayFinish(&released,&count,AUDIO_WAIT_NS);
        if(R_FAILED(rc)) {
            if(rc==KERNELRESULT(TimedOut)) continue;
            report_rc("wait",rc);goto failed;
        }
        if(!count) continue;
        lift_audio_diag_backend(AB_RELEASE,count);
        if(count!=1 || !released) {lift_audio_diag_error(20,count?count:0xffffffffu);goto failed;}
        unsigned idx=DEVICE_BUFFERS;
        for(unsigned i=0;i<DEVICE_BUFFERS;i++) if(released==&device[i]) {idx=i;break;}
        if(idx==DEVICE_BUFFERS) {lift_audio_diag_error(21,0xffffffffu);goto failed;}
        if(ticket_valid[idx]) __atomic_store_n(&played,ticket[idx],__ATOMIC_RELEASE);
        ticket_valid[idx]=0;
        AudioOutBuffer *next=&device[(idx+2)%DEVICE_BUFFERS];
        int16_t *dst=next->buffer; uint32_t last=0; int filled=0; unsigned pcm_frames=0;

        if (buffering && (lift_audio_ring_count(&ring)>=GRAINS_PER_BUFFER || __atomic_load_n(&drain_requests,__ATOMIC_ACQUIRE))) {buffering=0;lift_audio_diag_backend(AB_RESUME,1);}
        for(unsigned i=0;i<GRAINS_PER_BUFFER;i++,dst+=LIFT_AUDIO_SAMPLES) {
            if(!buffering && lift_audio_ring_pop(&ring,dst)) { last=__atomic_load_n(&ring.read_pos,__ATOMIC_RELAXED); filled=1; pcm_frames+=LIFT_AUDIO_FRAMES; lift_audio_diag_backend(AB_POP_FRAMES,LIFT_AUDIO_FRAMES); }
            else {memset(dst,0,LIFT_AUDIO_SAMPLES*sizeof(*dst));lift_audio_diag_backend(AB_ZERO_FRAMES,LIFT_AUDIO_FRAMES); if(!buffering) { ++underruns; buffering=1;lift_audio_diag_backend(AB_UNDERRUN,1);lift_audio_diag_backend(AB_REBUFFER,1); }}
        }
        ticket[(idx+2)%DEVICE_BUFFERS]=last; ticket_valid[(idx+2)%DEVICE_BUFFERS]=filled;
        rc=audoutAppendAudioOutBuffer(next);
        if(R_FAILED(rc)){report_rc("append",rc);goto failed;}
        lift_audio_diag_backend(AB_APPEND,1);
        lift_audio_diag_backend(AB_DEVICE_SAMPLES,DEVICE_BYTES/sizeof(int16_t));
        lift_audio_diag_backend(AB_DEVICE_PCM_SAMPLES,pcm_frames*2u);
        int nonzero=0;for(unsigned i=0;i<DEVICE_BYTES/sizeof(int16_t);i++)nonzero|=((int16_t *)next->buffer)[i]!=0;
        if(nonzero)lift_audio_diag_backend(AB_APPEND_NONZERO,1);
    }
    return;
failed:
    lift_audio_diag_state(-1);__atomic_store_n(&state,-1,__ATOMIC_RELEASE);
}
static void audio_cleanup(void) {
    lift_audio_diag_state(-1);__atomic_store_n(&state,-1,__ATOMIC_RELEASE);
    if (!__atomic_exchange_n(&worker_live,0,__ATOMIC_ACQ_REL)) return;
    __atomic_store_n(&stop_requested,1,__ATOMIC_RELEASE);
    threadWaitForExit(&worker);threadClose(&worker);
    Result rc=audoutStopAudioOut();report_rc("stop",rc);audoutExit();
    for(unsigned i=0;i<DEVICE_BUFFERS;i++){free(device[i].buffer);device[i].buffer=NULL;}
}
int lift_audio_open(void) {
    int expected=0;
    if(!__atomic_compare_exchange_n(&state,&expected,2,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE)) {
        /* Another opener is initializing: wait for its final state (caller holds no runtime
         * lock, see lift_hle_io audio actions) so this port never reports a device that is
         * not running yet. */
        while(expected==2){pause_producer();expected=__atomic_load_n(&state,__ATOMIC_ACQUIRE);}
        return expected==1;
    }
    lift_audio_diag_state(2);
    Result rc=audoutInitialize();report_rc("initialize",rc);
    if(R_FAILED(rc)) goto unavailable;
    if(audoutGetSampleRate()!=48000 || audoutGetChannelCount()!=2 || audoutGetPcmFormat()!=PcmFormat_Int16) {
        lift_audio_diag_error(22,0xffffffffu);goto exit_service;
    }
    for(unsigned i=0;i<DEVICE_BUFFERS;i++) {
        device[i].buffer=memalign(DEVICE_BYTES,DEVICE_BYTES);
        if(!device[i].buffer) {lift_audio_diag_error(23,0xffffffffu);goto free_buffers;}
        device[i].buffer_size=DEVICE_BYTES;device[i].data_size=DEVICE_BYTES;
    }
    rc=audoutStartAudioOut();report_rc("start",rc);if(R_FAILED(rc)) goto free_buffers;
    rc=threadCreate(&worker,audio_worker,NULL,NULL,0x40000,0x2c,-2);report_rc("thread_create",rc);
    if(R_FAILED(rc)) goto stop_service;
    rc=threadStart(&worker);report_rc("thread_start",rc);
    if(R_FAILED(rc)) {threadClose(&worker);goto stop_service;}
    __atomic_store_n(&worker_live,1,__ATOMIC_RELEASE);
    atexit(audio_cleanup);
    /* Publish running only once the worker exists; a worker that already failed (-1) wins. */
    expected=2;
    int ready=__atomic_compare_exchange_n(&state,&expected,1,0,__ATOMIC_ACQ_REL,__ATOMIC_ACQUIRE);
    lift_audio_diag_state(ready?1:-1);
    return ready;
stop_service:
    lift_audio_diag_state(-1);__atomic_store_n(&state,-1,__ATOMIC_RELEASE);report_rc("stop",audoutStopAudioOut());
free_buffers:
    for(unsigned i=0;i<DEVICE_BUFFERS;i++){free(device[i].buffer);device[i].buffer=NULL;}
exit_service:
    audoutExit();
unavailable:
    lift_audio_diag_state(-1);__atomic_store_n(&state,-1,__ATOMIC_RELEASE);return 0;
}
unsigned lift_audio_submit_checked_port(unsigned port,const void *input,unsigned frames,unsigned format,const int32_t volume[8]) {
    unsigned channels=lift_audio_channels(format), bytes=lift_audio_sample_bytes(format);
    const unsigned char *samples=input;
    unsigned offered=frames;
    if(!active() || !samples || !channels) {lift_audio_diag_add(port,AD_DROP_BACKEND,frames);return 0;}
    while(frames && active()) {
        int16_t grain[LIFT_AUDIO_SAMPLES]={0};unsigned n=frames<LIFT_AUDIO_FRAMES?frames:LIFT_AUDIO_FRAMES;
        lift_audio_convert(grain,samples,n,format,volume);
        lift_audio_diag_block(port,samples,n,format,grain);
        int accepted=0;
        while(active()) {
            if (mutexTryLock(&producer_mutex)) {
                int queued=active() && lift_audio_ring_push(&ring,grain);
                mutexUnlock(&producer_mutex);
                if (queued) {accepted=1;break;}
            }
            if (active()) pause_producer();
        }
        if(!accepted)break;
        lift_audio_diag_add(port,AD_ACCEPTED,n);
        samples+=n*channels*bytes;frames-=n;
    }
    if(frames)lift_audio_diag_add(port,AD_DROP_BACKEND,frames);
    return offered-frames;
}
void lift_audio_submit_port(unsigned port,const void *input,unsigned frames,unsigned format,const int32_t volume[8]) {
    (void)lift_audio_submit_checked_port(port,input,frames,format,volume);
}
void lift_audio_submit(const void *input,unsigned frames,unsigned format,const int32_t volume[8]) {
    lift_audio_submit_port(AUDIO_DIAG_OTHER,input,frames,format,volume);
}
void lift_audio_drain(void) {
    __atomic_add_fetch(&drain_requests,1,__ATOMIC_ACQ_REL);
    uint32_t target=lift_audio_ring_produced(&ring);
    while(active() && (int32_t)(__atomic_load_n(&played,__ATOMIC_ACQUIRE)-target)<0) pause_producer();
    __atomic_sub_fetch(&drain_requests,1,__ATOMIC_ACQ_REL);
}

#ifdef LIFT_AUDIO_TEST
void lift_audio_test_shutdown(void) { audio_cleanup(); }
#endif
