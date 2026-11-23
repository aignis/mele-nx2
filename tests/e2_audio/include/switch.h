#ifndef AUDIO_SWITCH_MOCK_H
#define AUDIO_SWITCH_MOCK_H
#include <stdint.h>
#include <stddef.h>
#include <pthread.h>
typedef uint32_t Result; typedef uint32_t u32; typedef uint64_t u64;
#define R_FAILED(x) ((x)!=0)
#define R_SUCCEEDED(x) ((x)==0)
#define KERNELRESULT(x) 0xea01u
#define PcmFormat_Int16 2
typedef struct AudioOutBuffer {struct AudioOutBuffer *next;void *buffer;u64 buffer_size,data_size,data_offset;} AudioOutBuffer;
typedef struct { unsigned locked; } Mutex;
int mutexTryLock(Mutex *); void mutexUnlock(Mutex *);
typedef struct {pthread_t thread;void (*fn)(void *);void *arg;} Thread;
Result audoutInitialize(void);void audoutExit(void);u32 audoutGetSampleRate(void);u32 audoutGetChannelCount(void);int audoutGetPcmFormat(void);
Result audoutStartAudioOut(void);Result audoutStopAudioOut(void);Result audoutAppendAudioOutBuffer(AudioOutBuffer *);Result audoutWaitPlayFinish(AudioOutBuffer **,u32 *,u64);
Result threadCreate(Thread *,void (*)(void *),void *,void *,size_t,int,int);Result threadStart(Thread *);Result threadWaitForExit(Thread *);void threadClose(Thread *);void svcSleepThread(int64_t);
#endif
