#ifndef T56_API_H
#define T56_API_H
#include <stdint.h>
#include <stddef.h>
#include "hle_call.h"
#define T56_BYTES 65536
typedef struct {const char *name,*route;char id[128];uint64_t begin,src,dst,args[38],end,size;int floating,wide;LiftHleResult want,result;uint8_t expected[T56_BYTES];} T56Case;
extern uint8_t *guest;extern const char *const t56_names[];extern const size_t t56_name_count;
extern const char *const t56_integer_modes[],*const t56_float_modes[];
void t56_setup(T56Case*,const char*,const char*,const char*,const char*,uint8_t*,uint64_t);
uint64_t t56_execute(T56Case*);
uint64_t t56_site(const char*);
int t56_token_live(void);
#endif
