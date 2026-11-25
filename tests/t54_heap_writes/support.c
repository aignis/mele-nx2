#define t52_token_live t54_token_live
#include "../t52_libc_publication/support.c"
#include "api.h"
uint8_t *t54_model_guest;
unsigned long long lift_tier2_counts[7],t54_model_tier2_counts[7];
#include <stdarg.h>
int __wrap_printf(const char*fmt,...){if(t54_token_live&&t54_token_live())abort();va_list a;va_start(a,fmt);int result=vprintf(fmt,a);va_end(a);return result;}
