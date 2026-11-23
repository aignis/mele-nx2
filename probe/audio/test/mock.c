#include "switch.h"
#include <assert.h>
#include <stdint.h>
static AudioOutBuffer *pending; static unsigned submitted, waited;
Result audoutInitialize(void){return 0;} void audoutExit(void){assert(submitted==94 && waited==94);}
u32 audoutGetSampleRate(void){return 48000;} u32 audoutGetChannelCount(void){return 2;} PcmFormat audoutGetPcmFormat(void){return PcmFormat_Int16;}
Result audoutStartAudioOut(void){return 0;} Result audoutStopAudioOut(void){return 0;}
Result audoutAppendAudioOutBuffer(AudioOutBuffer *p){assert(!pending && p && !((uintptr_t)p->buffer & 4095) && p->buffer_size==4096 && p->data_size==4096); const int16_t *s=p->buffer; for(int i=0;i<1024;i++){assert(s[i*2]==s[i*2+1] && s[i*2]>=-8000 && s[i*2]<=8000);} pending=p;submitted++;return 0;}
Result audoutWaitPlayFinish(AudioOutBuffer **p,u32 *n,u64 timeout){assert(pending && timeout==5000000000ULL);*p=pending;*n=1;pending=0;waited++;return 0;}
