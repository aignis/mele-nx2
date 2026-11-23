/* SPDX-License-Identifier: GPL-2.0-or-later
 * 8-to-2 matrix adapted from shadPS4 src/core/libraries/audio/sdl_audio_out.cpp:402-420
 * (shadPS4 project, GPL-2.0-or-later). LFE is omitted. */
#include "lift_audio_core.h"
#include <string.h>
int lift_audio_ring_push(LiftAudioRing *r, const int16_t *samples) {
    uint32_t w=__atomic_load_n(&r->write_pos,__ATOMIC_RELAXED);
    uint32_t rd=__atomic_load_n(&r->read_pos,__ATOMIC_ACQUIRE);
    if ((uint32_t)(w-rd)>=LIFT_AUDIO_RING_SIZE) return 0;
    memcpy(r->samples[w % LIFT_AUDIO_RING_SIZE],samples,sizeof r->samples[0]);
    __atomic_store_n(&r->write_pos,w+1,__ATOMIC_RELEASE); return 1;
}
int lift_audio_ring_pop(LiftAudioRing *r,int16_t *samples) {
    uint32_t rd=__atomic_load_n(&r->read_pos,__ATOMIC_RELAXED);
    uint32_t w=__atomic_load_n(&r->write_pos,__ATOMIC_ACQUIRE);
    if (rd==w) return 0;
    memcpy(samples,r->samples[rd % LIFT_AUDIO_RING_SIZE],sizeof r->samples[0]);
    __atomic_store_n(&r->read_pos,rd+1,__ATOMIC_RELEASE); return 1;
}
uint32_t lift_audio_ring_produced(const LiftAudioRing *r) {return __atomic_load_n(&r->write_pos,__ATOMIC_ACQUIRE);}
static int32_t gain(int16_t v,int32_t vol) {if(vol<0)vol=0;if(vol>32768)vol=32768;return (int32_t)(((int64_t)v*vol)/32768);}
static int16_t sat(int64_t v) {return v>32767?32767:v< -32768?-32768:(int16_t)v;}
void lift_audio_convert(int16_t *out,const int16_t *in,unsigned frames,unsigned channels,const int32_t volume[8]) {
    for(unsigned i=0;i<frames;i++,in+=channels) {
        int16_t v[8]; memcpy(v,in,channels*sizeof(*v));
        int64_t l=gain(v[0],volume[0]),r=gain(v[1],volume[1]);
        if(channels==8) {
            int64_t center=gain(v[2],volume[2]);
            l+=(23170*(center+gain(v[4],volume[4])+gain(v[6],volume[6])))/32768;
            r+=(23170*(center+gain(v[5],volume[5])+gain(v[7],volume[7])))/32768;
        }
        out[2*i]=sat(l);out[2*i+1]=sat(r);
    }
}
