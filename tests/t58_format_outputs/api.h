#ifndef T58_API_H
#define T58_API_H
#include <stdint.h>
#include <stddef.h>
#include "hle_call.h"
#define T58_BYTES 65536
#define T58_BEGIN 0x0c000000ULL
typedef struct{uint64_t address,size,order;} T58Write;
typedef struct{const char*name,*route;char id[128];uint64_t args[38],begin,dst,va,ret;unsigned count,serial;int osz,is_va,console;T58Write writes[17];uint8_t expected[T58_BYTES],mask[T58_BYTES];uint32_t order[T58_BYTES];}T58Case;
extern uint8_t *guest,*t58_model_guest;extern int t58_model_running;extern const char*const t58_names[];extern const size_t t58_name_count;
uint64_t t58_model_hle_dispatch_frame(const char*,const uint64_t*,LiftHleResult*);
void t58_setup(T58Case*,const char*,const char*,const char*,uint8_t*);
uint64_t t58_execute(T58Case*);uint64_t t58_site(const char*);int t58_token_live(void),t58_try_format_lock(void);
void t58_model_note(uint64_t,uint64_t);void t58_format_waiting(void);
void t58_logs_clear(int);const char*t58_logs(int);
#endif
