#ifndef T257_PAGE_CENSUS_H
#define T257_PAGE_CENSUS_H
/* T257 / M3: first-touch census of the guest arena (AArch64 host bench under qemu-aarch64 only).
 * The NRO never links this file and the arena size is unchanged. */
#include <stdint.h>

#define T257_PAGE_SHIFT 12u
#define T257_CTX_NONE 0u     /* classified offline from PC/LR */
#define T257_CTX_IO_READ 1u  /* read() into the arena: kernel write, replayed in user space */
#define T257_CTX_IO_WRITE 2u /* write() from the arena: kernel read, touched in user space */

/* Starts the census on [base, base+size): every page becomes PROT_NONE; returns 0 or -errno.
 * dir receives the snapshots and census.log.  Accesses before this call are not counted. */
int t257_begin_range(uint8_t *base, uint64_t size, const char *dir);
/* Host bench entry: uses guest/LIFT_GUEST_SIZE and $T257_DIR; inactive when T257_DIR is unset. */
void t257_begin(void);
int t257_active(void);
/* Writes <dir>/<tag>.bin (one record per touched page) and a T257_SNAPSHOT line. */
void t257_snapshot(const char *tag, uint64_t flip);
/* Stops counting and reopens the whole range read/write. */
void t257_stop(const char *why);
/* Flip hooks (lift_render_job.c): before_flip runs before any JOBDUMP read and returns 1 when this
 * flip is the logo target (dump requested); after_flip receives the PM4 draw/dispatch counts. */
int t257_before_flip(uint64_t id);
void t257_after_flip(uint64_t id, uint32_t draws, uint32_t dispatches);

typedef struct {
    uint64_t faults, esr_seen, esr_missing, inferred_write_only, reads, writes, touched, io_pages;
} T257Totals;
void t257_totals(T257Totals *out);
#endif
