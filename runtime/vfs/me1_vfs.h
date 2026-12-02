/* Read-only asset VFS. Host paths and FILE handles never enter guest memory. */
#ifndef ME1_VFS_H
#define ME1_VFS_H
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

#define ME1_VFS_PATH_MAX 4096
enum {
    ME1_VFS_OK = 0, ME1_VFS_INVALID = -1, ME1_VFS_NOT_FOUND = -2,
    ME1_VFS_MOUNT = -3, ME1_VFS_RANGE = -4, ME1_VFS_IO = -5,
    ME1_VFS_STALE = -6
};
enum { ME1_VFS_SET = 0, ME1_VFS_CUR = 1, ME1_VFS_END = 2 };

typedef struct {
    const char *key;  /* ASCII lowercase, relative, '/' separators; sorted. */
    const char *path; /* Actual relative path, preserving original case. */
    uint64_t size;
} Me1VfsEntry;

typedef struct {
    char root[ME1_VFS_PATH_MAX];
    const Me1VfsEntry *entries;
    size_t count;
} Me1Vfs;

/* Caller owns the struct; initialize with {0} and close before reusing it. */
typedef struct { FILE *stream; uint64_t size; } Me1VfsFile;

int me1_vfs_normalize(const char *path, char *key, size_t capacity);
int me1_vfs_init(Me1Vfs *vfs, const char *root, const Me1VfsEntry *entries, size_t count);
int me1_vfs_lookup(const Me1Vfs *vfs, const char *path, const Me1VfsEntry **entry);
int me1_vfs_stat(const Me1Vfs *vfs, const char *path, uint64_t *size);
int me1_vfs_open(const Me1Vfs *vfs, const char *path, Me1VfsFile *file);
int me1_vfs_read(Me1VfsFile *file, void *buffer, size_t bytes, size_t *read_bytes);
int me1_vfs_seek(Me1VfsFile *file, int64_t offset, int origin);
int me1_vfs_tell(Me1VfsFile *file, uint64_t *position);
int me1_vfs_close(Me1VfsFile *file);
#endif
