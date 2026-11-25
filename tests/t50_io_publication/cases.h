#pragma once
#include <stdint.h>
#include <stddef.h>
typedef struct {const char *name;uint64_t args[38],address,ret;size_t size;uint8_t expected[4098];} T50Case;
void t50_prepare(const char *id,uint8_t *guest,uint64_t address,T50Case *c);
uint64_t t50_call(const char *name,uint8_t *guest,uint64_t *args);
