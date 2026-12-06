#define _GNU_SOURCE
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

#include "lift_render_job.h"

static int g_session_logs = 0;
static int g_terminal_logs = 0;
static int g_saw_ok_log = 0;

uint64_t me1_heap_top(void) { return 0x10000000ull; }
uint64_t me1_direct_top(void) { return 0x40800000ull; }

void lift_session_log_line(const char *line) {
    g_session_logs++;
    if (line && strstr(line, "jobdump_write ok")) g_saw_ok_log = 1;
}

void lift_terminal_record(const char *event, const void *payload, size_t length) {
    (void)event;
    (void)payload;
    (void)length;
    g_terminal_logs++;
}

int main(void) {
    const uint64_t guest_size = 0x41000000ull;
    uint8_t *guest = (uint8_t *)mmap(NULL, (size_t)guest_size, PROT_READ | PROT_WRITE,
                                     MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0);
    assert(guest != MAP_FAILED);

    /* Build a PM4 stream at 0x100000 with:
     * - 500 pointers inside [0x40000000, me1_direct_top()) that must be skipped
     * - 2500 pointers in [me1_direct_top(), guest_size) (>2048 PM4 ranges) */
    const uint64_t pm4_addr = 0x00100000ull;
    uint32_t *pm4 = (uint32_t *)(void *)(guest + pm4_addr);
    uint32_t dw = 0;
    for (uint32_t i = 0; i < 500; ++i) {
        uint64_t ptr = 0x40000000ull + (uint64_t)i * 0x1000ull;
        pm4[dw++] = (3u << 30) | (2u << 16) | (0x76u << 8); /* SET_SH_REG, n=3 */
        pm4[dw++] = 0x0010u;
        pm4[dw++] = (uint32_t)(ptr & 0xffffffffu);
        pm4[dw++] = (uint32_t)(ptr >> 32);
    }
    for (uint32_t i = 0; i < 2500; ++i) {
        uint64_t ptr = 0x40800000ull + (uint64_t)(i % 128u) * 0x1000ull;
        pm4[dw++] = (3u << 30) | (2u << 16) | (0x76u << 8); /* SET_SH_REG, n=3 */
        pm4[dw++] = 0x0010u;
        pm4[dw++] = (uint32_t)(ptr & 0xffffffffu);
        pm4[dw++] = (uint32_t)(ptr >> 32);
    }

    char dir_tmpl[] = "/tmp/me1_t3856_XXXXXX";
    char *dir = mkdtemp(dir_tmpl);
    assert(dir != NULL);

    setenv("ME1_JOBDUMP", "1", 1);
    setenv("ME1_JOBDUMP_DIR", dir, 1);
    setenv("ME1_JOBDUMP_FLIPS", "1", 1);

    char status[128];
    assert(lift_jobdump_get_status(status, sizeof(status)) == 0);
    assert(strcmp(status, "idle") == 0);

    lift_render_set_guest(guest, guest_size);
    lift_render_note_pm4(pm4_addr, dw);
    lift_render_flip(0, 0);

    int st = lift_jobdump_get_status(status, sizeof(status));
    printf("status=%d msg='%s' session_logs=%d terminal_logs=%d\n",
           st, status, g_session_logs, g_terminal_logs);
    assert(st == 2);
    assert(strncmp(status, "ok ", 3) == 0);
    assert(strstr(status, "MB") != NULL);
    assert(g_session_logs >= 4);
    assert(g_terminal_logs >= 4);
    assert(g_saw_ok_log == 1);

    char cap_path[512];
    snprintf(cap_path, sizeof(cap_path), "%s/flip_001.me1cap", dir);
    struct stat sb;
    assert(stat(cap_path, &sb) == 0);
    assert(sb.st_size > 0);

    FILE *f = fopen(cap_path, "rb");
    assert(f != NULL);
    uint32_t hdr[6] = {0};
    assert(fread(hdr, sizeof(hdr), 1, f) == 1);
    fclose(f);
    assert(hdr[0] == 0x4631454du && hdr[1] == 0x454d4152u && hdr[2] == 1u);
    assert(hdr[3] == 1u); /* 1 span */
    assert(hdr[4] >= 1u); /* merged ranges */
    printf("verified %s size=%lld ranges=%u\n", cap_path, (long long)sb.st_size, hdr[4]);

    unlink(cap_path);
    rmdir(dir);
    munmap(guest, (size_t)guest_size);
    return 0;
}
