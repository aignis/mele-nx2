#pragma once
#include <stdint.h>
#ifdef __SWITCH__
#include <switch.h>
typedef struct {Thread thread;} PThread;
#else
#include <pthread.h>
typedef struct {pthread_t thread;void (*fn)(void*);void *arg;int core,priority;} PThread;
#endif
uint64_t p_ticks(void);
uint64_t p_frequency(void);
void p_sleep(uint64_t ns);
void p_yield(void);
int p_init(uint64_t *mask,int cores[2]);
int p_spawn(PThread*,void (*fn)(void*),void*,int core,int priority);
int p_start(PThread*);
int p_join(PThread*);
int p_close(PThread*);
int p_self(int *core,int *priority,uint64_t *mask);
