/* Switch-side platform layer for the real libc/libm/heapwatch HLE from runtime/bare.
 * Provides what bare gets from its linker script, boot code and trampoline.S. */
#include <stdint.h>
#include <stdio.h>

/* Guest memory window. On bare this is a 3.5 GB .bss array; on the NRO it is a pointer
 * to an arena that the runtime must map before any hle_dispatch call (NOT done yet:
 * NULL until then, so any HLE touching guest memory faults visibly at a small address).
 * The bare sources are compiled from a copy with `extern uint8_t guest[]` rewritten to
 * `extern uint8_t *guest` (see Makefile.runtime-lift), so no source edit in runtime/bare. */
uint8_t *guest;

void me1_log(const char *s, uint64_t v) { printf("%s0x%llx\n", s, (unsigned long long)v); }
void me1_puts(const char *s) { puts(s); }
unsigned me1_trace_budget;
void me1_memcpy_note(uint64_t n) { (void)n; }   /* pd3_entry.c diagnostic hook */

/* shim_fret_bits/shim_fret_set, shim_args/shim_ret live in trampoline.S (linked). */

/* Data blobs bare embeds with .incbin (OrbisTOC.bin, filelist.txt): empty here
 * (start == end). Fios in-memory TOC/listing therefore sees zero-length data. */
const uint8_t toc_blob_start[1] = {0};
extern const uint8_t toc_blob_end[] __attribute__((alias("toc_blob_start")));
const char filelist_start[1] = {0};
extern const char filelist_end[] __attribute__((alias("filelist_start")));

/* Semihosting replacement for the GNM driver copy (bare uses `hlt #0xf000`). All operations
 * report failure, so live PM4 files are not written; the driver's counters/logs still run. */
int64_t sh(uint64_t op, void *blk) {
    static int once;
    if (!once) { once = 1; printf("LIFT_HLE_UNIMPL sh(semihosting) first op=0x%llx\n", (unsigned long long)op); }
    (void)blk;
    return -1;
}
