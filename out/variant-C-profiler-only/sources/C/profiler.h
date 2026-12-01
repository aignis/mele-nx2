#pragma once
#include <stdint.h>
#include <stddef.h>
#define PF_FIBERS 64
#ifndef PF_DEPTH
#define PF_DEPTH 128
#endif
#ifndef PF_RECORDS
#define PF_RECORDS 4096
#endif
enum { PF_ENTER=1, PF_RETURN, PF_UNKNOWN, PF_HLE_IN, PF_HLE_OUT, PF_ROOT, PF_END, PF_CALLBACK, PF_TAIL };
enum { PF_VALID=1, PF_UNROOTED=2, PF_EXIT=4, PF_OVERFLOW=8, PF_MISMATCH=16, PF_HLE=32, PF_BUSY=64, PF_INACTIVE=128, PF_PENDING=256 };
typedef struct { uint64_t ns,thread,fiber,generation,function,depth,coverage,lost,overflows; uint64_t shim,site,hle_depth,hle_lifetime,hle_route,wait_kind,wait_known,hle_known; } PfSample;
/* Configure once, before any guest owner starts. No live reconfiguration. */
int pf_configure(int enabled);
enum { PF_BIND_OK=0, PF_BIND_CAPACITY=-1, PF_BIND_CONFLICT=-2 };
typedef struct { uint64_t capacity,conflict,key,requested_owner,existing_owner; int result; } PfRejections;
/* NULL retires the caller. Failed binding leaves it unbound and preserves the
 * foreign owner. A change of native owner starts a fresh generation. */
int pf_activate(void *identity, uint64_t thread);
void pf_rejections(PfRejections *out);
void pf_reset(void *identity);
void pf_event(unsigned kind,uint64_t fn,uintptr_t host_sp);
void pf_sample(uint64_t ns);
/* One sampler; owner identity fixed by caller before guest starts. 0 selects all. */
void pf_sample_thread(uint64_t ns,uint64_t thread);
/* Published prefix is immutable; one writer may read it while sampling. */
size_t pf_records(const PfSample **out);
uint64_t pf_lost(void);
typedef struct {uint64_t thread,kind,function,sp,top_function,top_sp,depth,hle,top_hle;} PfFailure;
/* Diagnostic copy; caller allocates, never called from a guest hook. */
size_t pf_failures(PfFailure *out,size_t cap);
void pf_bridge(void);

/* Owner publishes only from the currently activated guest context. Snapshot is
 * copied under the same fiber lock as the logical stack, never joined later. */
void pf_hle_publish(int slot,uint64_t shim,uint64_t site,uint64_t depth,uint64_t lifetime,uint64_t route);
void pf_wait_publish(unsigned kind,int active);

typedef struct {uint64_t sequence,key,requested,existing,thread,generation;unsigned kind;} PfBindTrace;
size_t pf_bind_trace(PfBindTrace *out,size_t cap);
