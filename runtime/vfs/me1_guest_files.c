#include "me1_guest_files.h"
#include <string.h>

static int valid(const Me1GuestFiles *fs) {
    return fs && fs->vfs && fs->memory && fs->size && fs->size <= SIZE_MAX;
}
static int path_copy(Me1GuestFiles *fs, uint64_t offset, char *path) {
    size_t i;
    if (!valid(fs)) return ME1_VFS_INVALID;
    if (offset >= fs->size) return ME1_VFS_RANGE;
    for (i = 0; i < ME1_VFS_PATH_MAX; ++i) {
        if ((uint64_t)i >= fs->size - offset) return ME1_VFS_RANGE;
        path[i] = (char)fs->memory[(size_t)offset + i];
        if (!path[i]) return ME1_VFS_OK;
    }
    return ME1_VFS_RANGE;
}
static Me1GuestFileSlot *find(Me1GuestFiles *fs, uint64_t handle) {
    size_t i;
    if (!valid(fs) || !handle) return NULL;
    for (i = 0; i < ME1_GUEST_FILE_LIMIT; ++i)
        if (fs->slots[i].id == handle) return &fs->slots[i];
    return NULL;
}
int me1_guest_files_init(Me1GuestFiles *fs, Me1Vfs *vfs, void *memory, uint64_t size) {
    if (!fs || !vfs || !memory || !size || size > SIZE_MAX) return ME1_VFS_INVALID;
    memset(fs, 0, sizeof *fs);
    fs->vfs = vfs; fs->memory = memory; fs->size = size; fs->next_id = 1;
    return ME1_VFS_OK;
}
int me1_guest_file_open(Me1GuestFiles *fs, uint64_t offset, uint64_t *handle) {
    char path[ME1_VFS_PATH_MAX];
    size_t i;
    int rc;
    if (!handle) return ME1_VFS_INVALID;
    *handle = 0;
    rc = path_copy(fs, offset, path);
    if (rc) return rc;
    /* Tokens never wrap or reuse a closed handle during this instance's life. */
    if (!fs->next_id) return ME1_VFS_RANGE;
    for (i = 0; i < ME1_GUEST_FILE_LIMIT; ++i) {
        Me1GuestFileSlot *slot = &fs->slots[i];
        if (slot->id) continue;
        rc = me1_vfs_open(fs->vfs, path, &slot->file);
        if (rc) return rc;
        slot->id = fs->next_id++;
        *handle = slot->id;
        return ME1_VFS_OK;
    }
    return ME1_VFS_RANGE;
}
int me1_guest_file_read(Me1GuestFiles *fs, uint64_t handle, uint64_t offset, uint64_t bytes, uint64_t *got) {
    Me1GuestFileSlot *slot;
    size_t n = 0;
    int rc;
    if (!got) return ME1_VFS_INVALID;
    *got = 0;
    slot = find(fs, handle);
    if (!slot) return ME1_VFS_INVALID;
    /* Validate the complete destination before advancing the file cursor. */
    if (offset > fs->size || bytes > fs->size - offset) return ME1_VFS_RANGE;
    rc = me1_vfs_read(&slot->file, fs->memory + (size_t)offset, (size_t)bytes, &n);
    *got = n;
    return rc;
}
int me1_guest_file_seek(Me1GuestFiles *fs, uint64_t handle, int64_t offset, int origin) {
    Me1GuestFileSlot *slot = find(fs, handle);
    return slot ? me1_vfs_seek(&slot->file, offset, origin) : ME1_VFS_INVALID;
}
int me1_guest_file_tell(Me1GuestFiles *fs, uint64_t handle, uint64_t *position) {
    Me1GuestFileSlot *slot;
    if (!position) return ME1_VFS_INVALID;
    *position = 0;
    slot = find(fs, handle);
    return slot ? me1_vfs_tell(&slot->file, position) : ME1_VFS_INVALID;
}
int me1_guest_file_stat(Me1GuestFiles *fs, uint64_t offset, uint64_t *size) {
    char path[ME1_VFS_PATH_MAX];
    int rc;
    if (!size) return ME1_VFS_INVALID;
    *size = 0;
    rc = path_copy(fs, offset, path);
    return rc ? rc : me1_vfs_stat(fs->vfs, path, size);
}
int me1_guest_file_close(Me1GuestFiles *fs, uint64_t handle) {
    Me1GuestFileSlot *slot = find(fs, handle);
    int rc;
    if (!slot) return ME1_VFS_INVALID;
    rc = me1_vfs_close(&slot->file);
    slot->id = 0;
    return rc;
}
int me1_guest_files_close_all(Me1GuestFiles *fs) {
    size_t i;
    int result = ME1_VFS_OK;
    if (!valid(fs)) return ME1_VFS_INVALID;
    for (i = 0; i < ME1_GUEST_FILE_LIMIT; ++i) {
        if (fs->slots[i].id) {
            int rc = me1_guest_file_close(fs, fs->slots[i].id);
            if (rc) result = rc;
        }
    }
    return result;
}
