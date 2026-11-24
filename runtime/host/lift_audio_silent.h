#pragma once
#include <stdint.h>
uint64_t me1_host_audio_call(const char *, const uint64_t *, uint8_t *, uint64_t, int);
void me1_host_audio_reset(void);
#ifdef ME1_HOST_AUDIO_TEST
void me1_host_audio_test_clock(uint64_t (*now)(void), void (*wait)(uint64_t));
#endif
