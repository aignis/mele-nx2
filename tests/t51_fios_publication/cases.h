#pragma once
#include "support.h"
typedef struct {const char*id;const char*name;uint64_t args[5],address,ret,pos,backend_pos,op_result,op_count;size_t size;uint8_t expected[8192];unsigned reads,seeks;uint64_t request;int fh,dh,op;} T51Case;
void t51_prepare(const char*,uint8_t*,uint64_t,T51Case*);
uint64_t t51_execute(T51Case*);
void t51_post(T51Case*);
