#include "lift_sync.h"
#include "lift_audio_sw2.h"
int lift_audio_open(void){lift_sync_assert_unlocked();return 1;}
void lift_audio_submit_port(unsigned p,const void*d,unsigned n,unsigned f,const int32_t v[8]){(void)p;(void)d;(void)n;(void)f;(void)v;lift_sync_assert_unlocked();}
void lift_audio_drain(void){lift_sync_assert_unlocked();}
