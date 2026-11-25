/* SPDX-License-Identifier: MIT
 *
 * Guest heap for the lifted corpus (NRO + host bench), outside runtime/bare.
 *
 * Why: runtime/bare/libc_shims.c serves malloc/free with a bump pointer plus a first-fit free list that never
 * splits or coalesces blocks (and scans the list linearly). With ME1's allocation churn the 768 MiB guest heap
 * (0x10000000..0x40000000) filled with holes although only ~415 MB were live, malloc(0x40) returned 0 and the
 * guest died (PROGRESS.md, "Heap del guest"). lift_heap_dispatch() serves the whole malloc family with the
 * allocator of lift_heap_core.c (boundary tags, split + coalesce, segregated lists). host_shim_hit calls it
 * before hle_dispatch, so runtime/bare is untouched; it is a weak call: a build that does not link this file
 * behaves as before.
 *
 * lift_heap_observe(): optional diagnostics (lift_heap_stats_on): a shadow table pointer -> requested size and one
 * HEAP_STAT line per second (live bytes/blocks, total requested, call counts, the serving allocator's top).
 */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include "lift_guest_arena.h"
#include "lift_heap_core.h"
#include "lift_videocore_invalidate.h"
#include "lift_sync.h"
#include "lift_guest_write.h"
#ifdef LIFT_GUEST_STORE_LEASE
#include "lift_heap_gate.h"
static LiftHeapGate g_heap_gate;
#endif
static LiftMutex g_heap_lock=LIFT_MUTEX_INITIALIZER(LIFT_LOCK_HEAP);
#ifdef __SWITCH__
#include <switch.h>
#else
#include <time.h>
#endif

int lift_heap_stats_on;
int lift_heap_enabled = 1;
extern uint64_t me1_heap_top(void);

static LiftHeap g_heap;
static int g_ready;
static int g_heap_zero;
/* Reentrant diagnostic query: me1_heap_top is redirected back here by the
 * existing platform adapter, including during initialization under g_heap_lock. */
static uint64_t g_published_top;

#define HEAP_START 0x10001000ull
#define HEAP_LIMIT 0x40000000ull     /* start of the direct-memory arena */



static LiftHeap *heap(void) {
    if (!g_ready) {
        uint64_t b = me1_heap_top();            /* bare's bump pointer: anything it already handed out stays */
        if (b < HEAP_START) b = HEAP_START;
        uint64_t end = HEAP_LIMIT < LIFT_GUEST_SIZE ? HEAP_LIMIT : LIFT_GUEST_SIZE;
        lift_heap_init(&g_heap, guest, b, end);
        const char *zero = getenv("ME1_HEAP_ZERO");
        g_heap_zero = zero && *zero && *zero != '0';
        g_ready = 1;
        printf("LIFT_HEAP_INIT base=0x%llx end=0x%llx size=%llu\n", (unsigned long long)g_heap.base,
               (unsigned long long)g_heap.end, (unsigned long long)(g_heap.end - g_heap.base));
    }
    return &g_heap;
}

/* Notifications belong to this activation; publish allocator state before callbacks. */
typedef struct {
 uint64_t addr[2],size[2];unsigned count;
 uint64_t out_address,out_value;
 const char *bad_op;uint64_t bad_p,bad_n,bad_top,bad_header,bad_return;
 unsigned bad_kind,bad_id;
} HeapNotifications;
#ifdef LIFT_VIDEOCORE
static void heap_notify_add(HeapNotifications *notes,uint64_t addr,uint64_t size) {
    if (!size) return;
    if (notes->count == 2) abort();
    unsigned i=notes->count++; notes->addr[i]=addr; notes->size[i]=size;
}
#else
#define heap_notify_add(notes,addr,size) ((void)0)
#endif
static void heap_notify_flush(const HeapNotifications *notes) {
#ifdef LIFT_SYNC_CHECKS
    for (unsigned i=0;i<lift_sync_depth;i++) if (lift_sync_stack[i]==&g_heap_lock) abort();
#endif
    if (notes->count) lift_sync_assert_unlocked();
    for (unsigned i=0;i<notes->count;i++) lift_vc_invalidate_checked(notes->addr[i],notes->size[i]);
}

static void heap_bad_note(HeapNotifications *notes,const char *op,uint64_t p,uint64_t n,const LiftHeap *h,const uint64_t *a,unsigned kind){
#ifdef ME1_HEAP_BAD_TRACE
 static unsigned bad;unsigned id=bad++;if(id>=24)return;
 notes->bad_id=id;notes->bad_kind=3;notes->bad_op=op;notes->bad_p=p;notes->bad_n=n;notes->bad_top=h->top;
 if(a[7]<LIFT_GUEST_SIZE && LIFT_GUEST_SIZE-a[7]>=8)memcpy(&notes->bad_return,guest+a[7],8);
 if(p>=h->base+16 && p<h->top)memcpy(&notes->bad_header,guest+p-16,8);
 (void)kind;
#else
 static unsigned bad_free,bad_realloc;unsigned id=kind==1?bad_free++:bad_realloc++;if(id>=24)return;
 notes->bad_id=id;notes->bad_kind=kind;notes->bad_op=op;notes->bad_p=p;notes->bad_n=n;notes->bad_top=h->top;
 if(p>=h->base+16 && p<h->top)memcpy(&notes->bad_header,guest+p-16,8);
 (void)a;
#endif
}
static void heap_outputs_publish(const HeapNotifications *notes){
 if(!notes->out_address)return;
 uint64_t token=lift_guest_write_begin(notes->out_address,8);
 memcpy(guest+notes->out_address,&notes->out_value,8);lift_guest_write_end(token);
}
static void heap_bad_flush(const HeapNotifications *notes){
 if(notes->bad_kind==1)printf("LIFT_HEAP_BAD_FREE p=0x%llx base=0x%llx top=0x%llx hdr=0x%llx via=%s\n",(unsigned long long)notes->bad_p,(unsigned long long)g_heap.base,(unsigned long long)notes->bad_top,(unsigned long long)notes->bad_header,notes->bad_op);
 else if(notes->bad_kind==2)printf("LIFT_HEAP_BAD_REALLOC p=0x%llx n=0x%llx top=0x%llx via=%s\n",(unsigned long long)notes->bad_p,(unsigned long long)notes->bad_n,(unsigned long long)notes->bad_top,notes->bad_op);
 else if(notes->bad_kind==3)printf("LIFT_HEAP_INVALID n=%u api=%s p=0x%llx size=0x%llx top=0x%llx hdr=0x%llx gret=0x%llx via=%s\n",notes->bad_id,notes->bad_op,(unsigned long long)notes->bad_p,(unsigned long long)notes->bad_n,(unsigned long long)notes->bad_top,(unsigned long long)notes->bad_header,(unsigned long long)notes->bad_return,notes->bad_op);
}

/* Return the sentinel before making changes whenever the normal HLE must run. */
static uint64_t lift_fast_heap_malloc_locked(uint8_t *base, uint64_t n, uint64_t unused1, uint64_t unused2) {
    (void)unused1; (void)unused2;
    if (base != guest || !g_ready || !lift_heap_enabled || lift_heap_stats_on) return UINT64_MAX;
    if (g_heap_zero) return UINT64_MAX;
    return lift_heap_malloc(&g_heap, n);
}
static uint64_t lift_fast_heap_free_locked(uint8_t *base, uint64_t p, uint64_t unused1, uint64_t unused2, HeapNotifications *notes) {
    (void)unused1; (void)unused2;
    if (base != guest || !g_ready || !lift_heap_enabled || lift_heap_stats_on) return UINT64_MAX;
#ifdef LIFT_VIDEOCORE
    uint64_t old_size = p ? lift_heap_usable_size(&g_heap, p) : 0;
    if (p && !old_size) return UINT64_MAX;
#else
    if (p && !lift_heap_usable_size(&g_heap, p)) return UINT64_MAX;
#endif
    if (p && !lift_heap_free(&g_heap, p)) return UINT64_MAX;
    heap_notify_add(notes,p, old_size);
    return 0;
}

extern unsigned long long lift_tier2_counts[7];
static uint64_t heap_realloc_notify(LiftHeap *h, uint64_t p, uint64_t n, HeapNotifications *notes) {
    uint64_t old_size = p ? lift_heap_usable_size(h,p) : 0;
    uint64_t result = lift_heap_realloc(h,p,n);
    if (result && p && n && result != p) {
        heap_notify_add(notes,p, old_size);
        heap_notify_add(notes,result, old_size < n ? old_size : n);
    } else if (result && p && n) {
        uint64_t new_size = lift_heap_usable_size(h, p);
        if (new_size < old_size) heap_notify_add(notes,p + new_size, old_size - new_size);
    }
    return result;
}
static uint64_t heap_calloc_notify(LiftHeap *h, uint64_t n, uint64_t size, HeapNotifications *notes) {
    uint64_t result = lift_heap_calloc(h,n,size);
    if (result) heap_notify_add(notes,result, n && size ? n * size : 1);
    return result;
}
static uint64_t lift_fast_heap_realloc_locked(uint8_t *base, uint64_t p, uint64_t n, uint64_t unused, HeapNotifications *notes) {
    (void)unused;
    if (base != guest || !g_ready || !lift_heap_enabled || lift_heap_stats_on) return UINT64_MAX;
    if (p && !lift_heap_usable_size(&g_heap,p)) return UINT64_MAX;
    uint64_t result = heap_realloc_notify(&g_heap,p,n,notes);
    __atomic_fetch_add(&lift_tier2_counts[2],1,__ATOMIC_RELAXED); return result;
}
static uint64_t lift_fast_heap_calloc_locked(uint8_t *base, uint64_t n, uint64_t size, uint64_t unused, HeapNotifications *notes) {
    (void)unused;
    if (base != guest || !g_ready || !lift_heap_enabled || lift_heap_stats_on) return UINT64_MAX;
    uint64_t result = heap_calloc_notify(&g_heap,n,size,notes);
    __atomic_fetch_add(&lift_tier2_counts[3],1,__ATOMIC_RELAXED); return result;
}

/* a[5]=rdi a[4]=rsi a[3]=rdx a[2]=rcx (shim_args order of host_shim_hit). Returns 1 if the call was served. */
static int lift_heap_dispatch_locked(const char *name, const uint64_t *a, uint64_t *ret, HeapNotifications *notes) {
    if (!lift_heap_enabled || !name) return 0;
    const char *op = name;
    uint64_t p0 = a[5], p1 = a[4], p2 = a[3];
    int ms = 0;
    if (!strncmp(name, "sceLibcMspace", 13)) { op = name + 13; ms = 1; p0 = a[4]; p1 = a[3]; p2 = a[2]; }
    if (ms ? (!strcmp(op, "Malloc")) : (!strcmp(op, "malloc"))) {
        *ret = lift_heap_malloc(heap(), p0);
        /* ME1_HEAP_ZERO=1: hand out zeroed blocks like the old bump allocator did (fresh arena = zero); the guest may rely on it. */
        if (g_heap_zero && *ret && p0 && *ret + p0 <= LIFT_GUEST_SIZE) memset(guest + *ret, 0, (size_t)p0);
        return 1;
    }
    if (ms ? (!strcmp(op, "Free")) : (!strcmp(op, "free"))) {
        LiftHeap *h = heap();
#ifdef LIFT_VIDEOCORE
        uint64_t old_size = p0 ? lift_heap_usable_size(h, p0) : 0;
#endif
        if (p0 && !lift_heap_free(h, p0)) {            /* not a live block of this heap: ignored, but say so (first 24) */
            heap_bad_note(notes,name,p0,0,h,a,1);
        }
        heap_notify_add(notes,p0, old_size);
        *ret = 0;
        return 1;
    }
    if (ms ? (!strcmp(op, "Calloc")) : (!strcmp(op, "calloc"))) { *ret = heap_calloc_notify(heap(), p0, p1,notes); return 1; }
    if (ms ? (!strcmp(op, "Realloc")) : (!strcmp(op, "realloc"))) {
        LiftHeap *h = heap();
        uint64_t bad0 = h->n_bad_free;
        *ret = heap_realloc_notify(h, p0, p1,notes);
        if (h->n_bad_free != bad0) {                    /* realloc of a pointer that is not a live block here */
            heap_bad_note(notes,name,p0,p1,h,a,2);
        }
        return 1;
    }
    if (ms ? (!strcmp(op, "Memalign")) : (!strcmp(op, "memalign") || !strcmp(op, "aligned_alloc"))) {
        *ret = lift_heap_memalign(heap(), p0, p1);
        return 1;
    }
    if (!ms) {
        if (!strcmp(op, "malloc_usable_size")) { *ret = lift_heap_usable_size(heap(), p0); return 1; }
        return 0;
    }
    if (!strcmp(op, "Reallocalign")) {                          /* (msp, ptr, size, align) */
        LiftHeap *h = heap();
        if (!p0) { *ret = lift_heap_memalign(h, p2, p1); return 1; }
        uint64_t old = lift_heap_usable_size(h, p0);
        uint64_t np = lift_heap_memalign(h, p2, p1);
        if (np) {
            memcpy(guest + np, guest + p0, old < p1 ? old : p1);
            uint64_t bad0 = h->n_bad_free;
            lift_heap_free(h, p0);
            heap_notify_add(notes,p0, old);
            heap_notify_add(notes,np, old < p1 ? old : p1);
#ifdef ME1_HEAP_BAD_TRACE
            if (h->n_bad_free != bad0) heap_bad_note(notes,name,p0,p1,h,a,2);
#endif
        }
        *ret = np;
        return 1;
    }
    if (!strcmp(op, "PosixMemalign")) {                         /* (msp, void **out, align, size) */
        uint64_t pp = lift_heap_memalign(heap(), p1, p2);
        if(p0 && p0<LIFT_GUEST_SIZE && 8<=LIFT_GUEST_SIZE-p0){notes->out_address=p0;notes->out_value=pp;}
        *ret = pp ? 0 : 12;                                     /* ENOMEM */
        return 1;
    }
    if (!strcmp(op, "MallocUsableSize")) { *ret = lift_heap_usable_size(heap(), p0); return 1; }
    return 0;                                                   /* Create/Destroy/MallocStats...: bare, no allocation */
}

/* ------------------------------------------------------------------------------------ shadow statistics */
#define SH_BITS 22u
#define SH_SIZE (1u << SH_BITS)
typedef struct { uint64_t ptr, size; } ShEntry;       /* ptr 0 = empty, ~0 = tombstone */
static ShEntry *g_sh;
static int g_shadow_failed;
static uint64_t g_live_bytes, g_live_blocks, g_total_req, g_peak_live, g_calls_alloc, g_calls_free, g_calls_realloc;
static uint64_t g_fail, g_unknown_free, g_largest;
static uint64_t g_last_sec;

static unsigned sh_hash(uint64_t p) { return (unsigned)(((p >> 4) * 0x9E3779B97F4A7C15ull) >> (64 - SH_BITS)); }
static void sh_put(uint64_t p, uint64_t n) {
    unsigned i = sh_hash(p);
    for (unsigned k = 0; k < SH_SIZE; k++, i = (i + 1) & (SH_SIZE - 1)) {
        if (g_sh[i].ptr == p) { g_live_bytes += n - g_sh[i].size; g_sh[i].size = n; return; }
        if (g_sh[i].ptr == 0 || g_sh[i].ptr == ~0ull) {
            g_sh[i].ptr = p; g_sh[i].size = n; g_live_bytes += n; g_live_blocks++; return;
        }
    }
}
static int sh_del(uint64_t p) {
    unsigned i = sh_hash(p);
    for (unsigned k = 0; k < SH_SIZE; k++, i = (i + 1) & (SH_SIZE - 1)) {
        if (g_sh[i].ptr == p) { g_live_bytes -= g_sh[i].size; g_live_blocks--; g_sh[i].ptr = ~0ull; return 1; }
        if (g_sh[i].ptr == 0) return 0;
    }
    return 0;
}

static uint64_t now_sec(void) {
#ifdef __SWITCH__
    return armTicksToNs(armGetSystemTick()) / 1000000000ull;
#else
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (uint64_t)ts.tv_sec;
#endif
}

static void report(void) {
    printf("HEAP_STAT live_bytes=%llu live_blocks=%llu total_req=%llu peak_live=%llu largest=%llu calls_alloc=%llu "
           "calls_free=%llu calls_realloc=%llu fail=%llu unknown_free=%llu heap_top=0x%llx",
           (unsigned long long)g_live_bytes, (unsigned long long)g_live_blocks, (unsigned long long)g_total_req,
           (unsigned long long)g_peak_live, (unsigned long long)g_largest, (unsigned long long)g_calls_alloc,
           (unsigned long long)g_calls_free, (unsigned long long)g_calls_realloc, (unsigned long long)g_fail,
           (unsigned long long)g_unknown_free, (unsigned long long)me1_heap_top());
    if (g_ready)
        printf(" core_live=%llu core_free=%llu core_free_blocks=%llu core_peak_top=0x%llx bad_free=%llu",
               (unsigned long long)g_heap.live_bytes, (unsigned long long)g_heap.free_bytes,
               (unsigned long long)g_heap.free_blocks, (unsigned long long)g_heap.peak_top,
               (unsigned long long)g_heap.n_bad_free);
    printf("%s", "\n");
}

static void lift_heap_observe_locked(const char *name, const uint64_t *a, uint64_t ret) {
    if (!lift_heap_stats_on || !name || g_shadow_failed) return;
    if (!g_sh) {
        g_sh = (ShEntry *)calloc(SH_SIZE, sizeof(ShEntry));
        if (!g_sh) { g_shadow_failed = 1; return; }
        g_last_sec = now_sec();
    }
    const char *op = name;
    uint64_t arg0 = a[5], arg1 = a[4], arg2 = a[3];
    if (!strncmp(name, "sceLibcMspace", 13)) { op = name + 13; arg0 = a[4]; arg1 = a[3]; arg2 = a[2]; }
    uint64_t n = 0;
    if (!strcmp(op, "malloc") || !strcmp(op, "Malloc")) {
        n = arg0 ? arg0 : 1; g_calls_alloc++;
        if (ret) { sh_put(ret, n); g_total_req += n; } else g_fail++;
    } else if (!strcmp(op, "calloc") || !strcmp(op, "Calloc")) {
        n = arg0 * arg1; g_calls_alloc++;
        if (ret) { sh_put(ret, n); g_total_req += n; } else g_fail++;
    } else if (!strcmp(op, "memalign") || !strcmp(op, "aligned_alloc") || !strcmp(op, "Memalign")) {
        n = arg1; g_calls_alloc++;
        if (ret) { sh_put(ret, n); g_total_req += n; } else g_fail++;
    } else if (!strcmp(op, "Reallocalign")) {
        n = arg1; g_calls_realloc++;
        if (arg0 && arg0 != ret) sh_del(arg0);
        if (ret) { sh_put(ret, n); g_total_req += n; } else g_fail++;
    } else if (!strcmp(op, "realloc") || !strcmp(op, "Realloc")) {
        n = arg1; g_calls_realloc++;
        if (arg0 && arg0 != ret) sh_del(arg0);
        if (ret) { sh_put(ret, n); g_total_req += n; } else if (n) g_fail++;
    } else if (!strcmp(op, "free") || !strcmp(op, "Free")) {
        g_calls_free++;
        if (arg0 && !sh_del(arg0)) g_unknown_free++;
    } else {
        (void)arg2;
        return;
    }
    if (n > g_largest) g_largest = n;
    if (g_live_bytes > g_peak_live) g_peak_live = g_live_bytes;
    uint64_t s = now_sec();
    if (s != g_last_sec) { g_last_sec = s; report(); }
}

uint64_t lift_heap_top(void) {
 return __atomic_load_n(&g_published_top,__ATOMIC_ACQUIRE);
}

static void heap_enter(void){
#ifdef LIFT_GUEST_STORE_LEASE
 lift_heap_gate_enter(&g_heap_gate,&g_heap_lock);
#else
 lift_mutex_lock(&g_heap_lock);
#endif
}
static void heap_leave(void){
#ifdef LIFT_GUEST_STORE_LEASE
 lift_heap_gate_leave(&g_heap_gate,&g_heap_lock);
#else
 lift_mutex_unlock(&g_heap_lock);
#endif
}
static int heap_name_known(const char *name){
 if(!name)return 0;
 if(!strncmp(name,"sceLibcMspace",13)){
  const char *op=name+13;
  return !strcmp(op,"Malloc")||!strcmp(op,"Free")||!strcmp(op,"Calloc")||!strcmp(op,"Realloc")||!strcmp(op,"Memalign")||!strcmp(op,"Reallocalign")||!strcmp(op,"PosixMemalign")||!strcmp(op,"MallocUsableSize");
 }
 return !strcmp(name,"malloc")||!strcmp(name,"free")||!strcmp(name,"calloc")||!strcmp(name,"realloc")||!strcmp(name,"memalign")||!strcmp(name,"aligned_alloc")||!strcmp(name,"malloc_usable_size");
}
static uint64_t heap_access_begin(int serves){
#ifdef LIFT_GUEST_STORE_LEASE
 if(serves){LiftHeap *h=heap();return lift_guest_write_begin(h->base,h->end-h->base);}
#else
 (void)serves;
#endif
 return 0;
}
static void heap_finish(uint64_t token,const HeapNotifications *notes){
 lift_guest_write_end(token);
 /* Keep domain ownership until the caller's separate output is published. */
 heap_outputs_publish(notes);
 __atomic_store_n(&g_published_top,g_ready?g_heap.top:0,__ATOMIC_RELEASE);
 heap_leave();heap_bad_flush(notes);heap_notify_flush(notes);
}
uint64_t lift_fast_heap_malloc(uint8_t *base,uint64_t n,uint64_t unused1,uint64_t unused2){
 HeapNotifications notes={0};heap_enter();
 uint64_t token=heap_access_begin(base==guest&&g_ready&&lift_heap_enabled&&!lift_heap_stats_on&&!g_heap_zero);
 uint64_t result=lift_fast_heap_malloc_locked(base,n,unused1,unused2);heap_finish(token,&notes);return result;
}
uint64_t lift_fast_heap_free(uint8_t *base,uint64_t p,uint64_t unused1,uint64_t unused2){
 HeapNotifications notes={0};heap_enter();
 uint64_t token=heap_access_begin(base==guest&&g_ready&&lift_heap_enabled&&!lift_heap_stats_on);
 uint64_t result=lift_fast_heap_free_locked(base,p,unused1,unused2,&notes);heap_finish(token,&notes);return result;
}
int lift_heap_dispatch(const char *name,const uint64_t *a,uint64_t *ret){
 /* The outer dispatcher probes this provider for unrelated HLE families too. */
 if(!heap_name_known(name))return 0;
 HeapNotifications notes={0};heap_enter();
 uint64_t token=heap_access_begin(lift_heap_enabled&&heap_name_known(name));
 int result=lift_heap_dispatch_locked(name,a,ret,&notes);heap_finish(token,&notes);return result;
}
void lift_heap_observe(const char *name,const uint64_t *a,uint64_t ret){
 heap_enter();lift_heap_observe_locked(name,a,ret);heap_leave();
}
uint64_t lift_fast_heap_realloc(uint8_t *base,uint64_t p,uint64_t n,uint64_t unused){
 HeapNotifications notes={0};heap_enter();
 uint64_t token=heap_access_begin(base==guest&&g_ready&&lift_heap_enabled&&!lift_heap_stats_on);
 uint64_t result=lift_fast_heap_realloc_locked(base,p,n,unused,&notes);heap_finish(token,&notes);return result;
}
uint64_t lift_fast_heap_calloc(uint8_t *base,uint64_t n,uint64_t size,uint64_t unused){
 HeapNotifications notes={0};heap_enter();
 uint64_t token=heap_access_begin(base==guest&&g_ready&&lift_heap_enabled&&!lift_heap_stats_on);
 uint64_t result=lift_fast_heap_calloc_locked(base,n,size,unused,&notes);heap_finish(token,&notes);return result;
}
