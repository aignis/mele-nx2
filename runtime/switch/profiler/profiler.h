#pragma once
#include <stdint.h>
#include <stddef.h>
#define PF_FIBERS 64
#define PF_DEPTH 128
#define PF_RECORDS 4096
enum { PF_ENTER=1, PF_RETURN, PF_UNKNOWN, PF_HLE_IN, PF_HLE_OUT, PF_ROOT, PF_END, PF_CALLBACK, PF_TAIL };
enum { PF_VALID=1, PF_UNROOTED=2, PF_EXIT=4, PF_OVERFLOW=8, PF_MISMATCH=16, PF_HLE=32, PF_BUSY=64, PF_INACTIVE=128 };
typedef struct { uint64_t ns,thread,fiber,generation,function,depth,coverage,lost,overflows; } PfSample;
/* Configure once, before any guest owner starts. No live reconfiguration. */
int pf_configure(int enabled);
void pf_activate(void *identity, uint64_t thread);
void pf_reset(void *identity);
void pf_event(unsigned kind,uint64_t fn,uintptr_t host_sp);
void pf_sample(uint64_t ns);
/* Only after sampler stopped; binary records are stable then. */
size_t pf_records(const PfSample **out);
uint64_t pf_lost(void);
void pf_bridge(void);
