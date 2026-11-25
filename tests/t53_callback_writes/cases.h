#ifndef T53_CASES_H
#define T53_CASES_H
#include <stdint.h>
#include <stddef.h>
#ifndef __cplusplus
#include <stdatomic.h>
#endif
typedef struct {const char *id;uint64_t address,n,size,ret,pv,fn;size_t bytes;int sort,reenter;uint8_t expected[8192];} T53Case;
extern uint8_t *guest;extern T53Case t53_current;
#ifndef __cplusplus
extern _Thread_local int t53_role;extern _Thread_local uint64_t t53_gsp;
extern atomic_uint t53_callbacks,t53_comparisons,t53_ready,t53_allow,t53_waiter_yields;
#endif
void t53_prepare(const char*,uint8_t*,uint64_t,T53Case*);
uint64_t t53_execute(T53Case*);
uint64_t t53_call(const char*,uint64_t,uint64_t,uint64_t,uint64_t);
uint64_t t53_callback_body(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t);
int t53_token_live(void);
extern void t53_callback_gate(void) __attribute__((weak));
#endif
