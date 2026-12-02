/* Read-only asset I/O: one interface, two backends.
 *
 * This is the platform layer the FIOS HLE (runtime/bare/libc_shims.c) sits on.
 * Today that HLE reaches the host through Arm semihosting with five ops --
 * sh_open / sh_flen / sh_close / sh_seek / sh_read (open/read/lseek/close/stat,
 * all offsets 64-bit). The same five ops are split here into a common interface
 * with two interchangeable backends so the logic can be exercised on the PC:
 *
 *   - me1_io_host.c  : stdio on the host filesystem (tests, and any PC harness).
 *   - me1_io_switch.c: libounce fs on the SD card, root sdmc:/... by default.
 *
 * Only one backend is linked into a binary. Both export the same symbols.
 *
 * Offsets and sizes are uint64_t. Reads never cross EOF: they return ME1_IO_OK
 * and report the short read in *got (got == 0 at/past EOF), which is exactly
 * how sh_read behaves for the HLE. Errors are the small negative codes below;
 * the switch backend maps libounce Result codes onto them so the HLE sees the
 * same vocabulary on both platforms.
 */
#ifndef ME1_IO_H
#define ME1_IO_H
#include <stddef.h>
#include <stdint.h>

#define ME1_IO_PATH_MAX 4096

enum {
    ME1_IO_OK = 0, ME1_IO_INVALID = -1, ME1_IO_NOT_FOUND = -2,
    ME1_IO_RANGE = -4, ME1_IO_IO = -5
};

/* Caller-owned opaque handle. `backend` is private to the linked backend
 * (host keeps a FILE* here; switch keeps a FsFile plus its cursor); never
 * touch it from outside. Initialize with {0} and reuse only after close. */
typedef struct Me1Io {
    uint64_t size;          /* cached size of the opened file */
    uint8_t backend[64];    /* backend-private storage */
    int opened;             /* 1 while a file is open */
} Me1Io;

/* Configure the backend root. host: a host directory ("" = paths used as-is).
 * switch: an sdmc prefix, default "sdmc:/". The root is concatenated to every
 * path at open() time. Single-threaded, like the rest of the VFS. */
int me1_io_set_root(const char *root);

int me1_io_open(Me1Io *io, const char *path);                        /* 0 or ME1_IO_* */
int me1_io_stat(Me1Io *io, uint64_t *size);                          /* size of open file */
int me1_io_seek(Me1Io *io, uint64_t offset);                         /* absolute lseek */
int me1_io_read(Me1Io *io, void *dst, uint64_t len, uint64_t *got);  /* read at cursor */
int me1_io_pread(Me1Io *io, uint64_t offset, void *dst, uint64_t len, uint64_t *got);
void me1_io_close(Me1Io *io);
#endif
