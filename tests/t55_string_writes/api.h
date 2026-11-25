#ifndef T55_API_H
#define T55_API_H
#include <stdint.h>
#include <stddef.h>
#define T55_BYTES 65536
#define T55_STEPS 8
typedef struct {uint64_t address,size;uint8_t data[256];} T55Write;
typedef struct {uint64_t args[38],ret;unsigned count;T55Write writes[2];uint8_t after[T55_BYTES];} T55Step;
typedef struct {const char *name,*id,*route;uint64_t begin;unsigned count,index;T55Step steps[T55_STEPS];uint8_t initial[T55_BYTES];} T55Case;
extern uint8_t *guest;
extern const char *const t55_ids[];extern const size_t t55_id_count;
void t55_setup(T55Case*,const char*,const char*,uint8_t*,uint64_t);
uint64_t t55_execute(T55Case*);
uint64_t t55_site(const char*);
int t55_token_live(void);
#endif
