/* Host-only bounded silent sink. Upstream audioout.cpp has one pending block per
 * port: the producer waits until that block is consumed by the periodic worker.
 * We represent the worker by a monotonic deadline instead of a thread. */
#define _POSIX_C_SOURCE 200809L
#include "lift_audio_silent.h"
#include "lift_hle_io.h"
#include "lift_sync.h"
#include <stdlib.h>
#include <pthread.h>
#include <stdint.h>
#include <string.h>
#include <time.h>

#define PORTS 16
#define HANDLE_FLAG 0x20000000u
typedef struct {
    int used, pending;
    uint64_t generation, deadline_ns, last_ns;
    uint32_t type, index, frames, sample_rate, channels, sample_bytes;
} Port;
static pthread_mutex_t mu = PTHREAD_MUTEX_INITIALIZER;
static pthread_cond_t cv;
static pthread_once_t once = PTHREAD_ONCE_INIT;
static Port ports[PORTS];
static int inited;
static int backpressure=1;
static void configure_mode(void){
    const char *mode=getenv("ME1_HOST_AUDIO_BACKPRESSURE");
    if(mode && strcmp(mode,"0") && strcmp(mode,"1")) abort();
    backpressure=!mode || strcmp(mode,"0")!=0;
}
static void init_cv(void) {
    configure_mode();
    pthread_condattr_t attr;
    pthread_condattr_init(&attr);
    pthread_condattr_setclock(&attr, CLOCK_MONOTONIC);
    pthread_cond_init(&cv, &attr);
    pthread_condattr_destroy(&attr);
}
static uint64_t monotonic_ns(void) {
    struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t);
    return (uint64_t)t.tv_sec * 1000000000ull + (uint64_t)t.tv_nsec;
}
#ifdef ME1_HOST_AUDIO_TEST
static uint64_t (*test_now)(void);
static void (*test_wait)(uint64_t);
void me1_host_audio_test_clock(uint64_t (*now)(void), void (*wait)(uint64_t)) {
    pthread_mutex_lock(&mu); test_now=now; test_wait=wait; pthread_mutex_unlock(&mu);
}
#endif
static uint64_t now_ns(void) {
#ifdef ME1_HOST_AUDIO_TEST
    if (test_now) return test_now();
#endif
    return monotonic_ns();
}
static void wait_deadline(uint64_t deadline) {
    lift_sync_assert_unlocked();
#ifdef ME1_HOST_AUDIO_TEST
    if (test_wait) { pthread_mutex_unlock(&mu); test_wait(deadline); pthread_mutex_lock(&mu); return; }
#endif
    struct timespec t={(time_t)(deadline/1000000000ull),(long)(deadline%1000000000ull)};
    (void)pthread_cond_timedwait(&cv,&mu,&t);
}
static int valid_range(uint64_t size, uint64_t p, uint64_t n) { return p && p <= size && n <= size-p; }
static int port_id(uint64_t h) {
    if ((h >> 32) || !(h & HANDLE_FLAG)) return -1;
    unsigned n=(unsigned)h & 0xffffu; return n<PORTS?(int)n:-1;
}
static unsigned channel_count(unsigned fmt) { return fmt==0||fmt==3?1:fmt==1||fmt==4?2:8; }
static unsigned sample_size(unsigned fmt) { return fmt==3||fmt==4||fmt==5||fmt==7?4:2; }
static int valid_type(unsigned t) { return t<=8 || t==14 || t==126 || t==127; }
static int valid_frames(unsigned n) { return n>=256 && n<=2048 && n%256==0; }
void me1_host_audio_reset(void) {
    lift_sync_assert_unlocked();
    pthread_once(&once,init_cv); pthread_mutex_lock(&mu);
    configure_mode();
    inited=0;
    for (int i=0;i<PORTS;i++) { ports[i].used=0; ports[i].pending=0; ++ports[i].generation; }
    pthread_cond_broadcast(&cv); pthread_mutex_unlock(&mu);
}
/* Caller owns mu. A close/reopen wakes blocked calls and invalidates their generation. */
static uint64_t output(int i, uint64_t ptr, uint64_t size) {
    Port *p=&ports[i]; uint64_t gen=p->generation;
    if (ptr && !valid_range(size,ptr,(uint64_t)p->frames*p->channels*p->sample_bytes))
        return ME1_AUDIO_ERROR_INVALID_POINTER;
    while (p->used && p->generation==gen && p->pending) {
        uint64_t now=now_ns();
        if (now>=p->deadline_ns) { p->last_ns=p->deadline_ns; p->pending=0; break; }
        wait_deadline(p->deadline_ns);
    }
    if (!p->used || p->generation!=gen) return ME1_AUDIO_ERROR_NOT_OPENED;
    if (!ptr) return 0;
    uint64_t now=now_ns();
    /* Ceil avoids consuming a partial frame early. One queued grain maximum. */
    uint64_t duration=((uint64_t)p->frames*1000000000ull+p->sample_rate-1)/p->sample_rate;
    p->deadline_ns=now+(backpressure?duration:0); p->pending=1;
    return (uint64_t)p->frames*p->channels;
}
uint64_t me1_host_audio_call(const char *name,const uint64_t *a,uint8_t *guest,uint64_t size,int strict) {
    uint64_t rdi=a[5],rsi=a[4],rdx=a[3];
    lift_sync_assert_unlocked();
    pthread_once(&once,init_cv); pthread_mutex_lock(&mu);
    uint64_t result=0;
    if (!strcmp(name,"sceAudioOutInit")) { inited=1; goto done; }
    if (!strcmp(name,"sceAudioOutOpen")) {
        uint32_t type=(uint32_t)rsi, index=(uint32_t)rdx, frames=(uint32_t)a[2], rate=(uint32_t)a[10], fmt=(uint32_t)a[11]&255;
        if (strict && !inited) result=ME1_AUDIO_ERROR_NOT_INIT;
        else if (strict && !valid_type(type)) result=ME1_AUDIO_ERROR_INVALID_PORT_TYPE;
        else if (!valid_frames(frames)) result=ME1_AUDIO_ERROR_INVALID_SIZE;
        else if (rate!=48000) result=ME1_AUDIO_ERROR_INVALID_SAMPLE_FREQ;
        else if (fmt>7) result=ME1_AUDIO_ERROR_INVALID_FORMAT;
        else {
            int i; for (i=0;i<PORTS && ports[i].used;i++);
            if (i==PORTS) result=ME1_AUDIO_ERROR_PORT_FULL;
            else { Port *p=&ports[i]; uint64_t gen=p->generation+1;
                *p=(Port){.used=1,.generation=gen,.type=type,.index=index,.frames=frames,.sample_rate=rate,.channels=channel_count(fmt),.sample_bytes=sample_size(fmt)};
                result=HANDLE_FLAG|((uint64_t)type<<16)|(unsigned)i;
            }
        }
        goto done;
    }
    if (!strcmp(name,"sceAudioOutOutputs")) {
        uint32_t count=(uint32_t)rsi, frames=0;
        int ids[25]; uint64_t generations[25], pointers[25];
        if (!count || count>25) { result=ME1_AUDIO_ERROR_PORT_FULL; goto done; }
        if (!valid_range(size,rdi,16ull*count)) { result=ME1_AUDIO_ERROR_INVALID_POINTER; goto done; }
        for (uint32_t j=0;j<count;j++) {
            uint64_t h; memcpy(&h,guest+rdi+16ull*j,8); memcpy(&pointers[j],guest+rdi+16ull*j+8,8);
            ids[j]=port_id(h);
            if(ids[j]<0) { result=ME1_AUDIO_ERROR_INVALID_PORT; goto done; }
            for(uint32_t k=0;k<j;k++) if(ids[k]==ids[j]) { result=ME1_AUDIO_ERROR_INVALID_PORT; goto done; }
            Port *p=&ports[ids[j]];
            if(!p->used) { result=ME1_AUDIO_ERROR_NOT_OPENED; goto done; }
            if(j && p->frames!=frames) { result=ME1_AUDIO_ERROR_INVALID_SIZE; goto done; }
            frames=p->frames; generations[j]=p->generation;
            if(pointers[j] && !valid_range(size,pointers[j],(uint64_t)p->frames*p->channels*p->sample_bytes)) {
                result=ME1_AUDIO_ERROR_INVALID_POINTER; goto done;
            }
        }
        /* Recheck the complete set after every wait: another producer may have
         * filled a port while the condition wait released the table mutex. */
        for (;;) {
            uint64_t earliest=UINT64_MAX, now=now_ns();
            for(uint32_t j=0;j<count;j++) {
                Port *p=&ports[ids[j]];
                if(!p->used || p->generation!=generations[j]) { result=ME1_AUDIO_ERROR_NOT_OPENED; goto done; }
                if(p->pending && now>=p->deadline_ns) { p->last_ns=p->deadline_ns; p->pending=0; }
                if(p->pending && p->deadline_ns<earliest) earliest=p->deadline_ns;
            }
            if(earliest==UINT64_MAX) break;
            wait_deadline(earliest);
        }
        uint64_t now=now_ns();
        for(uint32_t j=0;j<count;j++) if(pointers[j]) {
            Port *p=&ports[ids[j]];
            p->deadline_ns=now+(backpressure?((uint64_t)p->frames*1000000000ull+p->sample_rate-1)/p->sample_rate:0);
            p->pending=1;
        }
        result=frames; goto done;
    }
    int i=port_id(rdi);
    if (i<0) { result=ME1_AUDIO_ERROR_INVALID_PORT; goto done; }
    Port *p=&ports[i];
    if (!p->used) { result=ME1_AUDIO_ERROR_NOT_OPENED; goto done; }
    if (!strcmp(name,"sceAudioOutOutput")) result=output(i,rsi,size);
    else if (!strcmp(name,"sceAudioOutClose")) {
        p->used=0; p->pending=0; ++p->generation; pthread_cond_broadcast(&cv);
    } else if (!strcmp(name,"sceAudioOutGetPortState")) {
        if(!valid_range(size,rsi,32)) result=ME1_AUDIO_ERROR_INVALID_POINTER;
        else { uint8_t *s=guest+rsi; memset(s,0,32);s[0]=1;s[2]=(uint8_t)p->channels;s[4]=127; }
    } else if (!strcmp(name,"sceAudioOutGetLastOutputTime")) {
        if(!valid_range(size,rsi,8)) result=ME1_AUDIO_ERROR_INVALID_POINTER;
        else {
            if(p->pending && now_ns()>=p->deadline_ns) { p->last_ns=p->deadline_ns; p->pending=0; }
            uint64_t us=p->last_ns/1000; memcpy(guest+rsi,&us,8);
        }
    }
done:
    pthread_mutex_unlock(&mu); return result;
}
