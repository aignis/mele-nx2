#ifndef T57_API_H
#define T57_API_H
#include <stdint.h>
#include <stddef.h>
#include "hle_call.h"
#define T57_BYTES 65536
typedef struct{uint64_t address,size;uint8_t data[16];} T57Write;
typedef struct {const char *name,*route;char id[128];uint64_t begin,args[38],width;unsigned count;int pair,is_f;LiftHleResult want,result;T57Write writes[2];uint8_t expected[T57_BYTES];} T57Case;
extern uint8_t *guest,*t57_model_guest;extern const char *const t57_names[],*const t57_modes[];extern const size_t t57_name_count;
int t57_model_dispatch_frame(const char*,const uint64_t*,uint64_t*,uint64_t,LiftHleResult*);
void t57_setup(T57Case*,const char*,const char*,const char*,const char*,uint8_t*,uint64_t);
uint64_t t57_execute(T57Case*);uint64_t t57_site(const char*);int t57_token_live(void);
#endif
