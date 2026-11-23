#ifndef FAKE_SWITCH_H
#define FAKE_SWITCH_H
#include <stdint.h>
typedef unsigned Result; typedef struct { int unused; } Mutex; typedef struct { int unused; } NWindow;
#define R_FAILED(x) ((x)!=0)
static inline void mutexLock(Mutex *m) {(void)m;} static inline void mutexUnlock(Mutex *m) {(void)m;}
NWindow *nwindowGetDefault(void); Result nwindowSetDimensions(NWindow *,uint32_t,uint32_t); Result nwindowSetCrop(NWindow *,int,int,int,int);
#endif
