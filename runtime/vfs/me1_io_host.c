/* Host backend for me1_io: stdio on the PC filesystem. */
#if !defined(_WIN32)
#define _FILE_OFFSET_BITS 64
#define _POSIX_C_SOURCE 200809L
#endif
#include "me1_io.h"
#include <errno.h>
#include <stdio.h>
#include <string.h>

typedef struct { FILE *stream; } Me1IoHost;
static Me1IoHost *host(Me1Io *io) { return (Me1IoHost *)(void *)io->backend; }

static char g_root[ME1_IO_PATH_MAX];   /* "" = paths used as-is */

int me1_io_set_root(const char *root) {
    size_t n = 0;
    if (!root) return ME1_IO_INVALID;
    while (root[n]) { if (++n >= ME1_IO_PATH_MAX) return ME1_IO_RANGE; }
    memcpy(g_root, root, n + 1);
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

static int seek_abs(FILE *stream, uint64_t offset) {
    if (offset > INT64_MAX) return ME1_IO_RANGE;
#if defined(_WIN32)
    return _fseeki64(stream, (int64_t)offset, SEEK_SET) ? ME1_IO_IO : ME1_IO_OK;
#else
    return fseeko(stream, (off_t)offset, SEEK_SET) ? ME1_IO_IO : ME1_IO_OK;
#endif
}

static int tell_pos(FILE *stream, uint64_t *position) {
#if defined(_WIN32)
    int64_t at = _ftelli64(stream);
#else
    off_t at = ftello(stream);
#endif
    if (at < 0) return ME1_IO_IO;
    *position = (uint64_t)at;
    return ME1_IO_OK;
}

int me1_io_open(Me1Io *io, const char *path) {
    char full[ME1_IO_PATH_MAX];
    FILE *stream;
    uint64_t size;
    int rc;
    if (!io || !path || io->opened) return ME1_IO_INVALID;
    memset(io, 0, sizeof *io);
    rc = join(path, full, sizeof full);
    if (rc) return rc;
    stream = fopen(full, "rb");
    if (!stream) return errno == ENOENT ? ME1_IO_NOT_FOUND : ME1_IO_IO;
    if (seek_abs(stream, 0)) { fclose(stream); return ME1_IO_IO; }
#if defined(_WIN32)
    if (_fseeki64(stream, 0, SEEK_END)) { fclose(stream); return ME1_IO_IO; }
#else
    if (fseeko(stream, 0, SEEK_END)) { fclose(stream); return ME1_IO_IO; }
#endif
    if (tell_pos(stream, &size)) { fclose(stream); return ME1_IO_IO; }
    if (seek_abs(stream, 0)) { fclose(stream); return ME1_IO_IO; }
    host(io)->stream = stream;
    io->size = size;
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
    return seek_abs(host(io)->stream, offset);
}

int me1_io_read(Me1Io *io, void *dst, uint64_t len, uint64_t *got) {
    FILE *stream;
    size_t n;
    if (!got) return ME1_IO_INVALID;
    *got = 0;
    if (!io || !io->opened || (!dst && len)) return ME1_IO_INVALID;
    stream = host(io)->stream;
    if (len > SIZE_MAX) return ME1_IO_RANGE;
    if (len) n = fread(dst, 1, (size_t)len, stream); else n = 0;
    *got = n;
    return ferror(stream) ? ME1_IO_IO : ME1_IO_OK;
}

int me1_io_pread(Me1Io *io, uint64_t offset, void *dst, uint64_t len, uint64_t *got) {
    FILE *stream;
    uint64_t saved;
    size_t n;
    int rc;
    if (!got) return ME1_IO_INVALID;
    *got = 0;
    if (!io || !io->opened || (!dst && len)) return ME1_IO_INVALID;
    stream = host(io)->stream;
    if (len > SIZE_MAX) return ME1_IO_RANGE;
    rc = tell_pos(stream, &saved);
    if (rc) return rc;
    rc = seek_abs(stream, offset);
    if (!rc) {
        if (len) n = fread(dst, 1, (size_t)len, stream); else n = 0;
        *got = n;
        rc = ferror(stream) ? ME1_IO_IO : ME1_IO_OK;
    }
    if (seek_abs(stream, saved) && !rc) rc = ME1_IO_IO;
    return rc;
}

void me1_io_close(Me1Io *io) {
    if (!io || !io->opened) return;
    if (host(io)->stream) fclose(host(io)->stream);
    memset(io, 0, sizeof *io);
}
