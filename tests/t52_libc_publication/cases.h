#ifndef T52_CASES_H
#define T52_CASES_H
#include <stdint.h>
#include <stddef.h>
typedef struct {const char *id,*name,*route;uint64_t dst,src,n,ret;int valid,overlap;size_t size;uint8_t expected[8192];} T52Case;
extern uint8_t *guest;
void t52_prepare(const char*,const char*,uint8_t*,uint64_t,T52Case*);
uint64_t t52_execute(T52Case*);
extern const char *const t52_ids[];
extern const size_t t52_id_count;
int t52_token_live(void);
#endif
