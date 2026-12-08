/* Test-only kernel model for lift_sync.h (LIFT_SYNC_KERNEL_STUB).
 * Mirrors the libnx names and the Horizon semantics the guard depends on:
 * a Mutex is one owner-tag word, svcArbitrateLock reports 0xE401 for a closed
 * KThread handle, and mutexIsLockedByCurrentThread answers from that word.
 * The implementation lives in the test so the model state is shared. */
#ifndef LIFT_SYNC_KERNEL_STUB_H
#define LIFT_SYNC_KERNEL_STUB_H
#include <stdint.h>
#include <stdbool.h>
typedef uint32_t u32;
typedef uint32_t Result;
typedef uint32_t Handle;
typedef struct { u32 word; } Mutex;
typedef struct { u32 cond; } CondVar;
#define INVALID_HANDLE 0xFFFFFFFFu
void mutexInit(Mutex *m);
void mutexLock(Mutex *m);
bool mutexTryLock(Mutex *m);
void mutexUnlock(Mutex *m);
bool mutexIsLockedByCurrentThread(const Mutex *m);
void condvarInit(CondVar *c);
Result condvarWaitTimeout(CondVar *c,Mutex *m,uint64_t timeout);
void condvarWakeOne(CondVar *c);
void condvarWakeAll(CondVar *c);
#endif
