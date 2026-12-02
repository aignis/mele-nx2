/* C11 read-only /app0 VFS. Requires a host C library, not the bare-metal HLE. */
#if !defined(_WIN32)
#define _FILE_OFFSET_BITS 64
#define _POSIX_C_SOURCE 200809L
#endif
#include "me1_vfs.h"
#include <limits.h>
#include <string.h>
#if !defined(_WIN32)
#include <sys/types.h>
#endif

static int separator(char c) { return c == '/' || c == '\\'; }
static char lower_ascii(char c) { return c >= 'A' && c <= 'Z' ? (char)(c + ('a' - 'A')) : c; }
static int bad_char(unsigned char c) {
    return c < 32 || c >= 127 || c == ':' || c == '*' || c == '?' || c == '"' || c == '<' || c == '>' || c == '|';
}

int me1_vfs_normalize(const char *path, char *key, size_t capacity) {
    size_t used = 0, total = 0;
    const char *p;
    if (!path || !key || capacity == 0 || path == key) return ME1_VFS_INVALID;
    key[0] = 0;
    /* Bound the input before scanning any components. */
    while (path[total]) { if (++total >= ME1_VFS_PATH_MAX) return ME1_VFS_RANGE; }
    p = path;
    if (separator(*p)) {
        const char *mount;
        size_t n = 0;
        while (separator(*p)) ++p;
        mount = p;
        while (*p && !separator(*p)) { ++p; ++n; }
        if (n != 4 || lower_ascii(mount[0]) != 'a' || lower_ascii(mount[1]) != 'p' || lower_ascii(mount[2]) != 'p' || mount[3] != '0') return ME1_VFS_MOUNT;
    }
    while (*p) {
        const char *part;
        size_t length, i;
        while (separator(*p)) ++p;
        part = p;
        while (*p && !separator(*p)) {
            if (bad_char((unsigned char)*p)) return ME1_VFS_INVALID;
            ++p;
        }
        length = (size_t)(p - part);
        if (!length || (length == 1 && part[0] == '.')) continue;
        if (length == 2 && part[0] == '.' && part[1] == '.') {
            if (!used) return ME1_VFS_INVALID;
            while (used && key[used - 1] != '/') --used;
            if (used) --used;
            key[used] = 0;
            continue;
        }
        if (used) {
            if (used + 1 >= capacity) return ME1_VFS_RANGE;
            key[used++] = '/';
        }
        if (length >= capacity - used) return ME1_VFS_RANGE;
        for (i = 0; i < length; ++i) key[used++] = lower_ascii(part[i]);
        key[used] = 0;
    }
    return ME1_VFS_OK;
}

int me1_vfs_init(Me1Vfs *vfs, const char *root, const Me1VfsEntry *entries, size_t count) {
    size_t i, n = 0;
    char key[ME1_VFS_PATH_MAX];
    if (!vfs) return ME1_VFS_INVALID;
    memset(vfs, 0, sizeof(*vfs));
    if (!root || !root[0] || (!entries && count)) return ME1_VFS_INVALID;
    while (root[n]) { if (++n >= sizeof(vfs->root)) return ME1_VFS_RANGE; }
    for (i = 0; i < count; ++i) {
        const Me1VfsEntry *e = &entries[i];
        if (!e->key || !e->path || !e->path[0] || separator(e->path[0]) || e->size > INT64_MAX) return ME1_VFS_INVALID;
        if (me1_vfs_normalize(e->path, key, sizeof key) || strcmp(key, e->key)) return ME1_VFS_INVALID;
        /* Reject non-canonical catalog paths, including hidden '..' traversal. */
        if (strlen(e->path) != strlen(key)) return ME1_VFS_INVALID;
        if (i && strcmp(entries[i - 1].key, e->key) >= 0) return ME1_VFS_INVALID;
    }
    memcpy(vfs->root, root, n + 1);
    vfs->entries = entries;
    vfs->count = count;
    return ME1_VFS_OK;
}

int me1_vfs_lookup(const Me1Vfs *vfs, const char *path, const Me1VfsEntry **entry) {
    char key[ME1_VFS_PATH_MAX];
    size_t low = 0, high;
    int rc;
    if (!vfs || !entry || !vfs->root[0]) return ME1_VFS_INVALID;
    *entry = 0;
    rc = me1_vfs_normalize(path, key, sizeof key);
    if (rc) return rc;
    high = vfs->count;
    while (low < high) {
        size_t mid = low + (high - low) / 2;
        if (strcmp(vfs->entries[mid].key, key) < 0) low = mid + 1;
        else high = mid;
    }
    if (low >= vfs->count || strcmp(vfs->entries[low].key, key)) return ME1_VFS_NOT_FOUND;
    *entry = &vfs->entries[low];
    return ME1_VFS_OK;
}

int me1_vfs_stat(const Me1Vfs *vfs, const char *path, uint64_t *size) {
    const Me1VfsEntry *entry;
    int rc;
    if (!size) return ME1_VFS_INVALID;
    *size = 0;
    rc = me1_vfs_lookup(vfs, path, &entry);
    if (!rc) *size = entry->size;
    return rc;
}

static int seek_absolute(FILE *stream, uint64_t offset) {
    if (offset > INT64_MAX) return ME1_VFS_RANGE;
#if defined(_WIN32)
    return _fseeki64(stream, (int64_t)offset, SEEK_SET) ? ME1_VFS_IO : ME1_VFS_OK;
#else
    _Static_assert(sizeof(off_t) >= 8, "VFS needs 64-bit file offsets");
    return fseeko(stream, (off_t)offset, SEEK_SET) ? ME1_VFS_IO : ME1_VFS_OK;
#endif
}

static int tell_stream(FILE *stream, uint64_t *position) {
#if defined(_WIN32)
    int64_t at = _ftelli64(stream);
#else
    off_t at = ftello(stream);
#endif
    if (at < 0) return ME1_VFS_IO;
    *position = (uint64_t)at;
    return ME1_VFS_OK;
}

int me1_vfs_open(const Me1Vfs *vfs, const char *path, Me1VfsFile *file) {
    const Me1VfsEntry *entry;
    char host[ME1_VFS_PATH_MAX];
    size_t root_len, path_len;
    FILE *stream;
    uint64_t actual;
    int rc;
    if (!file || file->stream) return ME1_VFS_INVALID;
    file->size = 0;
    rc = me1_vfs_lookup(vfs, path, &entry);
    if (rc) return rc;
    root_len = strlen(vfs->root);
    path_len = strlen(entry->path);
    if (root_len + 1 + path_len >= sizeof host) return ME1_VFS_RANGE;
    memcpy(host, vfs->root, root_len);
    host[root_len] = '/';
    memcpy(host + root_len + 1, entry->path, path_len + 1);
    stream = fopen(host, "rb");
    if (!stream) return ME1_VFS_IO;
#if defined(_WIN32)
    rc = _fseeki64(stream, 0, SEEK_END) ? ME1_VFS_IO : ME1_VFS_OK;
#else
    rc = fseeko(stream, 0, SEEK_END) ? ME1_VFS_IO : ME1_VFS_OK;
#endif
    if (!rc) rc = tell_stream(stream, &actual);
    if (!rc && actual != entry->size) rc = ME1_VFS_STALE;
    if (!rc) rc = seek_absolute(stream, 0);
    if (rc) { fclose(stream); return rc; }
    file->stream = stream;
    file->size = actual;
    return ME1_VFS_OK;
}

int me1_vfs_read(Me1VfsFile *file, void *buffer, size_t bytes, size_t *read_bytes) {
    if (!read_bytes) return ME1_VFS_INVALID;
    *read_bytes = 0;
    if (!file || !file->stream || (!buffer && bytes)) return ME1_VFS_INVALID;
    if (bytes) *read_bytes = fread(buffer, 1, bytes, file->stream);
    return ferror(file->stream) ? ME1_VFS_IO : ME1_VFS_OK;
}

int me1_vfs_tell(Me1VfsFile *file, uint64_t *position) {
    if (!file || !file->stream || !position) return ME1_VFS_INVALID;
    return tell_stream(file->stream, position);
}

int me1_vfs_seek(Me1VfsFile *file, int64_t offset, int origin) {
    uint64_t base, target;
    int rc;
    if (!file || !file->stream) return ME1_VFS_INVALID;
    switch (origin) {
    case ME1_VFS_SET: base = 0; break;
    case ME1_VFS_CUR:
        rc = tell_stream(file->stream, &base);
        if (rc) return rc;
        break;
    case ME1_VFS_END: base = file->size; break;
    default: return ME1_VFS_INVALID;
    }
    if (offset < 0) {
        uint64_t magnitude = (uint64_t)(-(offset + 1)) + 1;
        if (magnitude > base) return ME1_VFS_RANGE;
        target = base - magnitude;
    } else {
        if (base > INT64_MAX || (uint64_t)offset > (uint64_t)INT64_MAX - base) return ME1_VFS_RANGE;
        target = base + (uint64_t)offset;
    }
    return seek_absolute(file->stream, target);
}

int me1_vfs_close(Me1VfsFile *file) {
    int rc;
    if (!file || !file->stream) return ME1_VFS_INVALID;
    rc = fclose(file->stream) ? ME1_VFS_IO : ME1_VFS_OK;
    file->stream = 0;
    file->size = 0;
    return rc;
}
