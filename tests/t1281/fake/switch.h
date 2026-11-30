#pragma once
#include <pthread.h>
#include <stdint.h>
typedef int Result;
typedef struct {pthread_t id;void(*fn)(void*);void*arg;} Thread;
#define R_FAILED(x) ((x)!=0)
Result threadCreate(Thread*,void(*)(void*),void*,void*,unsigned,int,int);
Result threadStart(Thread*);
void threadWaitForExit(Thread*);
void threadClose(Thread*);
void svcSleepThread(int64_t);
uint64_t armGetSystemTick(void);
static inline uint64_t armTicksToNs(uint64_t v){return v;}
