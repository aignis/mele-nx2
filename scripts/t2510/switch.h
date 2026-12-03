#pragma once
/* Only platform services outside the exercised path are stubs. */
#include <stdint.h>
typedef int64_t s64; typedef uint32_t u32; typedef int32_t s32;
#define AppletOperationMode_Console 1
#define TsLocation_Internal 0
#define R_SUCCEEDED(x) ((x)==0)
static inline unsigned fsdevCommitDevice(const char *p){(void)p;return 0;}
static inline void svcSleepThread(s64 t){(void)t;}
static inline int appletGetOperationMode(void){return 0;}
static inline int psmInitialize(void){return -1;}
static inline int psmGetBatteryChargePercentage(u32 *p){(void)p;return -1;}
static inline void psmExit(void){}
static inline int tsInitialize(void){return -1;}
static inline int tsGetTemperatureMilliC(int x,s32 *p){(void)x;(void)p;return -1;}
static inline void tsExit(void){}

