#pragma once
#include <stdint.h>
#ifdef MC_T38_PENDING
#define MC_PHASES 6
#define MC_WEAK_PHASE -1
#else
#define MC_PHASES 7
#define MC_WEAK_PHASE 0
#endif
#define MC_TARGET UINT64_C(100000000)
typedef struct {uint64_t iterations,samples,hits,misses,bad,mp_bad,first,last,first_expected,first_observed,first_aux;int first_kind,core,priority,svc_rc,final_core,final_priority,final_svc_rc;uint64_t mask,final_mask;} MCWorkerResult;
typedef struct {const char *name;uint64_t start,end,frequency;int workers,error,cancelled,preemption,goal_reached;MCWorkerResult w[4];} MCResult;
int mc_init(uint64_t *mask,int cores[2]);
int mc_run(int phase,uint64_t duration_ns,MCResult *result,int (*poll)(void*),void *arg);
uint64_t mc_duration_ns(int phase);
