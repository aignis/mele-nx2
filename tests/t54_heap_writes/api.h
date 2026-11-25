#ifndef T54_API_H
#define T54_API_H
#include <stdint.h>
#include <stddef.h>
typedef struct {int provider;uint8_t *mem;uint64_t p,q,guard,out;const char *id;uint64_t result;} T54Case;
extern uint8_t *guest,*t54_model_guest;
extern unsigned long long lift_tier2_counts[7],t54_model_tier2_counts[7];
extern int lift_heap_stats_on,lift_heap_enabled,t54_model_stats_on,t54_model_enabled;
int lift_heap_dispatch(const char*,const uint64_t*,uint64_t*);
int t54_model_dispatch(const char*,const uint64_t*,uint64_t*);
uint64_t hle_dispatch(const char*,const uint64_t*),t54_model_hle_dispatch(const char*,const uint64_t*);
uint64_t lift_fast_heap_malloc(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_heap_calloc(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_heap_realloc(uint8_t*,uint64_t,uint64_t,uint64_t),lift_fast_heap_free(uint8_t*,uint64_t,uint64_t,uint64_t);
uint64_t t54_model_fast_malloc(uint8_t*,uint64_t,uint64_t,uint64_t),t54_model_fast_calloc(uint8_t*,uint64_t,uint64_t,uint64_t),t54_model_fast_realloc(uint8_t*,uint64_t,uint64_t,uint64_t),t54_model_fast_free(uint8_t*,uint64_t,uint64_t,uint64_t);
int t54_core_check(void),t54_model_core_check(void),t54_core_try_lock(void),t54_bare_try_lock(void);
uint64_t t54_core_top(void),t54_model_core_top(void),t54_bare_top(void),t54_model_bare_top(void);
uint64_t t54_call(T54Case*,int,const char*,uint64_t,uint64_t,uint64_t,uint64_t);
void t54_setup(T54Case*,int,uint8_t*,const char*,uint64_t);
uint64_t t54_step(T54Case*,int);
void t54_verify(T54Case*,int);
int t54_token_live(void);
#endif
