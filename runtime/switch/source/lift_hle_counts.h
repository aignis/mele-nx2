#pragma once
#include <stdint.h>
#define LIFT_HLE_COUNT_ROWS 2048
/* Diagnostic counts, not timings. Site is the bridge's guest PLT identity;
 * zero denotes a direct/nested shim call without bridge attribution. */
enum { LHC_GENERAL, LHC_FAST, LHC_FAST_FALLBACK, LHC_ROUTES };
enum { LHC_NONE, LHC_CLASSIFY, LHC_SELECT };
typedef struct {
 uint64_t identity,site; const char *name;
 uint64_t calls[LHC_ROUTES],cache_hit,cache_miss;
 uint64_t pointer_hit,pointer_miss;
 uint64_t eq[3],prefix[3],matches[3];
} LiftHleCountRow;
typedef struct {
 uint64_t tid,generation,dropped; unsigned used;
 LiftHleCountRow rows[LIFT_HLE_COUNT_ROWS];
} LiftHleCounts;
typedef struct { void *previous; unsigned previous_phase; uint64_t generation; } LiftHleCountScope;
#ifdef LIFT_HLE_COUNTS
/* E2 integration (30 -> 150): compile dispatch + generated libc + generated
 * fast trampoline with -DLIFT_HLE_COUNTS (EXTRA_CFLAGS forwards to GENCFLAGS).
 * Flip owner publishes boundaries only. Principal observes flip >=30, calls
 * begin, observes >=150, calls end then read outside a signal handler. Record
 * requested + acknowledged boundaries: this is the principal's observed window,
 * not proof of an instantaneous cross-thread cutoff. Copy/dump only after end.
 * Name pointers refer to immutable runtime import strings; aggregate rows by
 * name/site for API totals. FAST_FALLBACK is an attempt, not another completed
 * call; it may share a row with GENERAL after shim identity zero. Sum GENERAL
 * plus FAST for completed bridge route counts. No counters measure CPU time.
 * str_eq/str_pref counts cover bare service classification/body selection;
 * platform/heap/videoout internals and libc string bytes are not measured.
 * Only the actual principal OS thread at slot -1 may begin/end/read. No
 * concurrent readers or signal-handler calls. Read only after end; copy out.
 * No IO/allocation/locks/callbacks per call. Full table drops are explicit. */
int lift_hle_counts_begin(void);
int lift_hle_counts_end(void);
int lift_hle_counts_read(LiftHleCounts *out);
void lift_hle_counts_enter(uint64_t identity,uint64_t site,const char *name,unsigned route,LiftHleCountScope *s);
void lift_hle_counts_leave(const LiftHleCountScope *s);
void lift_hle_counts_service(const char *name,LiftHleCountScope *s);
void lift_hle_counts_name(const char *name,int hit);
unsigned lift_hle_counts_phase(unsigned phase);
void lift_hle_counts_pointer(int hit);
void lift_hle_counts_compare(int prefix,int match);
void lift_hle_counts_fast(uint64_t site,unsigned fallback);
#else
#define lift_hle_counts_enter(i,s,n,r,f) ((void)0)
#define lift_hle_counts_leave(s) ((void)0)
#define lift_hle_counts_service(n,s) ((void)0)
#define lift_hle_counts_name(n,h) ((void)0)
#define lift_hle_counts_phase(p) (0u)
#define lift_hle_counts_pointer(h) ((void)0)
#define lift_hle_counts_compare(p,m) ((void)0)
#endif
