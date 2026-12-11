#include "engine.h"
#include "status.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void){uint64_t mask;int cores[2];assert(!mc_init(&mask,cores));MCResult r;assert(mc_run(3,50000000,&r,0,0));assert(!strcmp(mc_status(3,&r),"ERROR"));printf("FAULT_CLEANUP_PASS error=%d\n",r.error);return 0;}
