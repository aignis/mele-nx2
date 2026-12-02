#include <stdint.h>
#include <stdbool.h>
typedef int Thread;typedef int Result;
#define R_FAILED(x) ((x)!=0)
static inline uint64_t armGetSystemTick(void){return 123;}
static inline uint64_t armTicksToNs(uint64_t x){return x;}
void svcSleepThread(int64_t);Result threadCreate(Thread*,void(*)(void*),void*,void*,unsigned,int,int);int threadStart(Thread*);void threadClose(Thread*);void threadWaitForExit(Thread*);
