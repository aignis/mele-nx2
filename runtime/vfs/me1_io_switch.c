/* Switch 2 backend for me1_io: libounce fs on the SD card (root sdmc:/...).
 *
 * Compiled with the libounce toolchain (aarch64, -D__SWITCH__ -D__SWITCH2__).
 * Uses the raw fs service (switch/services/fs.h) instead of the fsdev stdio
 * layer: paths are relative to the SD-card filesystem, reads are pread-style
 * by offset, and libounce Result codes are mapped onto the ME1_IO_* vocabulary
 * the FIOS HLE expects.
 */
#include "me1_io.h"
#include <switch.h>
#include <string.h>

typedef struct { FsFile file; uint64_t pos; } Me1IoSwitch;
static Me1IoSwitch *sw(Me1Io *io) { return (Me1IoSwitch *)(void *)io->backend; }

static char g_root[ME1_IO_PATH_MAX] = "sdmc:/";
static FsFileSystem g_sdmc;
static int g_sdmc_ready;

int me1_io_set_root(const char *root) {
    size_t n = 0;
    if (!root) return ME1_IO_INVALID;
    while (root[n]) { if (++n >= ME1_IO_PATH_MAX) return ME1_IO_RANGE; }
    memcpy(g_root, root, n + 1);
    return ME1_IO_OK;
}

/* nn::fs module is 2; description 1 is PathNotFound (MAKERESULT(2,1) == 0x202). */
static int map_result(Result rc) {
    if (R_SUCCEEDED(rc)) return ME1_IO_OK;
    if (R_MODULE(rc) == 2 && R_DESCRIPTION(rc) == 1) return ME1_IO_NOT_FOUND;
    return ME1_IO_IO;
}

static int ensure_sdmc(void) {
    Result rc;
    if (g_sdmc_ready) return ME1_IO_OK;
    rc = fsInitialize();
    if (R_FAILED(rc)) return ME1_IO_IO;
    rc = fsOpenSdCardFileSystem(&g_sdmc);
    if (R_FAILED(rc)) return ME1_IO_IO;
    g_sdmc_ready = 1;
    return ME1_IO_OK;
}

static int join(const char *path, char *out, size_t capacity) {
    size_t r = strlen(g_root), p = strlen(path), n = 0, sep;
    if (p >= capacity) return ME1_IO_RANGE;
    if (!g_root[0]) { memcpy(out, path, p + 1); return ME1_IO_OK; }
    sep = (g_root[r - 1] != '/' && g_root[r - 1] != '\\');
    if (r + sep + p >= capacity) return ME1_IO_RANGE;
    memcpy(out, g_root, r); n += r;
    if (sep) out[n++] = '/';
    memcpy(out + n, path, p + 1);
    return ME1_IO_OK;
}

/* "sdmc:/x" -> "x"; anything else is already FS-relative. */
static const char *fs_path(const char *full) {
    if (!strncmp(full, "sdmc:/", 6)) return full + 6;
    if (!strncmp(full, "sdmc:", 5)) return full + 5;
    return full;
}

int me1_io_open(Me1Io *io, const char *path) {
    char full[ME1_IO_PATH_MAX];
    s64 size;
    Result rc;
    int r;
    if (!io || !path || io->opened) return ME1_IO_INVALID;
    memset(io, 0, sizeof *io);
    r = join(path, full, sizeof full);
    if (r) return r;
    r = ensure_sdmc();
    if (r) return r;
    rc = fsFsOpenFile(&g_sdmc, fs_path(full), FsOpenMode_Read, &sw(io)->file);
    if (R_FAILED(rc)) return map_result(rc);
    rc = fsFileGetSize(&sw(io)->file, &size);
    if (R_FAILED(rc)) { fsFileClose(&sw(io)->file); return ME1_IO_IO; }
    io->size = (uint64_t)size;
    sw(io)->pos = 0;
    io->opened = 1;
    return ME1_IO_OK;
}

int me1_io_stat(Me1Io *io, uint64_t *size) {
    if (!size) return ME1_IO_INVALID;
    *size = 0;
    if (!io || !io->opened) return ME1_IO_INVALID;
    *size = io->size;
    return ME1_IO_OK;
}

int me1_io_seek(Me1Io *io, uint64_t offset) {
    if (!io || !io->opened) return ME1_IO_INVALID;
    if (offset > INT64_MAX) return ME1_IO_RANGE;
    sw(io)->pos = offset;
    return ME1_IO_OK;
}

static int read_at(Me1Io *io, uint64_t offset, void *dst, uint64_t len, uint64_t *got) {
    u64 n = 0;
    Result rc;
    if (offset > INT64_MAX) return ME1_IO_RANGE;
    rc = fsFileRead(&sw(io)->file, (s64)offset, dst, len, FsReadOption_None, &n);
    *got = n;
    return R_SUCCEEDED(rc) ? ME1_IO_OK : ME1_IO_IO;
}

int me1_io_read(Me1Io *io, void *dst, uint64_t len, uint64_t *got) {
    int rc;
    if (!got) return ME1_IO_INVALID;
    *got = 0;
    if (!io || !io->opened || (!dst && len)) return ME1_IO_INVALID;
    rc = read_at(io, sw(io)->pos, dst, len, got);
    if (!rc) sw(io)->pos += *got;
    return rc;
}

int me1_io_pread(Me1Io *io, uint64_t offset, void *dst, uint64_t len, uint64_t *got) {
    if (!got) return ME1_IO_INVALID;
    *got = 0;
    if (!io || !io->opened || (!dst && len)) return ME1_IO_INVALID;
    return read_at(io, offset, dst, len, got);
}

void me1_io_close(Me1Io *io) {
    if (!io || !io->opened) return;
    fsFileClose(&sw(io)->file);
    memset(io, 0, sizeof *io);
}
