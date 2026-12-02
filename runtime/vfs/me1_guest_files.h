#ifndef ME1_GUEST_FILES_H
#define ME1_GUEST_FILES_H
#include "me1_vfs.h"
#define ME1_GUEST_FILE_LIMIT 32
typedef struct { Me1VfsFile file; uint64_t id; } Me1GuestFileSlot;
/* Host-owned state. Never copy this structure or its pointers into guest RAM.
 * Single-threaded API; caller must serialize calls when adding guest threads. */
typedef struct {
    Me1Vfs *vfs;
    uint8_t *memory;
    uint64_t size, next_id;
    Me1GuestFileSlot slots[ME1_GUEST_FILE_LIMIT];
} Me1GuestFiles;
/* Initialize fresh state only. Close all handles before reinitialization. */
int me1_guest_files_init(Me1GuestFiles *fs, Me1Vfs *vfs, void *memory, uint64_t size);
int me1_guest_file_open(Me1GuestFiles *fs, uint64_t path_offset, uint64_t *handle);
int me1_guest_file_read(Me1GuestFiles *fs, uint64_t handle, uint64_t offset, uint64_t bytes, uint64_t *got);
int me1_guest_file_seek(Me1GuestFiles *fs, uint64_t handle, int64_t offset, int origin);
int me1_guest_file_tell(Me1GuestFiles *fs, uint64_t handle, uint64_t *position);
int me1_guest_file_stat(Me1GuestFiles *fs, uint64_t path_offset, uint64_t *size);
int me1_guest_file_close(Me1GuestFiles *fs, uint64_t handle);
int me1_guest_files_close_all(Me1GuestFiles *fs);
#endif
