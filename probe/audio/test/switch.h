#ifndef AUDIO_TEST_SWITCH_H
#define AUDIO_TEST_SWITCH_H
#include <stdint.h>
#include <stdbool.h>
typedef uint32_t u32; typedef uint64_t u64; typedef uint32_t Result;
#define R_FAILED(x) ((x)!=0)
#define R_SUCCEEDED(x) ((x)==0)
typedef enum { PcmFormat_Int16 = 2 } PcmFormat;
typedef struct AudioOutBuffer { struct AudioOutBuffer *next; void *buffer; u64 buffer_size, data_size, data_offset; } AudioOutBuffer;
Result audoutInitialize(void); void audoutExit(void); u32 audoutGetSampleRate(void); u32 audoutGetChannelCount(void); PcmFormat audoutGetPcmFormat(void);
Result audoutStartAudioOut(void); Result audoutStopAudioOut(void); Result audoutAppendAudioOutBuffer(AudioOutBuffer *); Result audoutWaitPlayFinish(AudioOutBuffer **,u32 *,u64);
#endif
