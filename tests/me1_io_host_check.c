/* Host test for the me1_io platform layer (host backend).
 *
 *   me1_io_host_check <root> <path> <size> <first-hex> <off> <off-hex>
 *
 * Verifies, through the common interface only:
 *   - open + stat report the expected size,
 *   - read at the cursor returns the expected first bytes,
 *   - pread at <off> returns the expected bytes (read from offset),
 *   - pread/read at or past EOF return ME1_IO_OK with got == 0,
 *   - the error paths (missing file, invalid args, use-after-close).
 * The hex arguments are lowercase/uppercase hex byte strings without spaces.
 */
#include "me1_io.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define CHECK(x) do { if (!(x)) { fprintf(stderr, "me1_io_host_check: FAIL at line %d\n", __LINE__); return 1; } } while (0)

static int hexval(char c) {
    if (c >= '0' && c <= '9') return c - '0';
    if (c >= 'a' && c <= 'f') return c - 'a' + 10;
    if (c >= 'A' && c <= 'F') return c - 'A' + 10;
    return -1;
}
static size_t hex_decode(const char *hex, unsigned char *out, size_t cap) {
    size_t n = 0, i;
    while (hex[n]) ++n;
    if ((n & 1) || n / 2 > cap) return 0;
    for (i = 0; i < n; i += 2) {
        int hi = hexval(hex[i]), lo = hexval(hex[i + 1]);
        if (hi < 0 || lo < 0) return 0;
        out[i / 2] = (unsigned char)((hi << 4) | lo);
    }
    return n / 2;
}

static int logic_checks(void) {
    Me1Io io = {0};
    uint64_t size = 0, got = 0;
    unsigned char buf[4];
    CHECK(me1_io_set_root("") == ME1_IO_OK);
    CHECK(me1_io_open(&io, "me1_io_definitely_missing_9f3a") == ME1_IO_NOT_FOUND);
    CHECK(me1_io_open(&io, NULL) == ME1_IO_INVALID);
    CHECK(me1_io_stat(&io, &size) == ME1_IO_INVALID && size == 0);
    CHECK(me1_io_seek(&io, 0) == ME1_IO_INVALID);
    CHECK(me1_io_read(&io, buf, 1, &got) == ME1_IO_INVALID && got == 0);
    CHECK(me1_io_pread(&io, 0, buf, 1, &got) == ME1_IO_INVALID && got == 0);
    CHECK(me1_io_open(&io, "missing") == ME1_IO_NOT_FOUND);
    me1_io_close(&io);
    CHECK(!io.opened);
    return 0;
}

static int file_checks(const char *root, const char *path, uint64_t expect_size,
                       const unsigned char *first, size_t first_len,
                       uint64_t off, const unsigned char *offbytes, size_t off_len) {
    Me1Io io = {0};
    uint64_t size = 0, got = 0;
    unsigned char buf[256];
    CHECK(me1_io_set_root(root) == ME1_IO_OK);
    CHECK(me1_io_open(&io, path) == ME1_IO_OK);
    CHECK(me1_io_stat(&io, &size) == ME1_IO_OK && size == expect_size);
    CHECK(first_len <= sizeof buf && off_len <= sizeof buf);
    memset(buf, 0, sizeof buf);
    CHECK(me1_io_read(&io, buf, first_len, &got) == ME1_IO_OK);
    CHECK(got == first_len && !memcmp(buf, first, first_len));
    memset(buf, 0, sizeof buf);
    CHECK(me1_io_pread(&io, off, buf, off_len, &got) == ME1_IO_OK);
    CHECK(got == off_len && !memcmp(buf, offbytes, off_len));
    CHECK(me1_io_pread(&io, expect_size, buf, sizeof buf, &got) == ME1_IO_OK && got == 0);
    CHECK(me1_io_pread(&io, expect_size + 16, buf, sizeof buf, &got) == ME1_IO_OK && got == 0);
    CHECK(me1_io_seek(&io, expect_size) == ME1_IO_OK);
    CHECK(me1_io_read(&io, buf, sizeof buf, &got) == ME1_IO_OK && got == 0);
    if (expect_size) {
        CHECK(me1_io_seek(&io, expect_size - 1) == ME1_IO_OK);
        CHECK(me1_io_read(&io, buf, 4, &got) == ME1_IO_OK && got == 1);
    }
    me1_io_close(&io);
    CHECK(!io.opened);
    CHECK(me1_io_stat(&io, &size) == ME1_IO_INVALID);
    return 0;
}

int main(int argc, char **argv) {
    unsigned char first[256], offbytes[256];
    size_t first_len, off_len;
    if (logic_checks()) return 1;
    if (argc != 7) {
        fprintf(stderr, "usage: %s <root> <path> <size> <first-hex> <off> <off-hex>\n", argv[0]);
        return 2;
    }
    first_len = hex_decode(argv[4], first, sizeof first);
    off_len = hex_decode(argv[6], offbytes, sizeof offbytes);
    CHECK(first_len > 0 && off_len > 0);
    if (file_checks(argv[1], argv[2], (uint64_t)strtoull(argv[3], NULL, 10),
                    first, first_len, (uint64_t)strtoull(argv[5], NULL, 10),
                    offbytes, off_len)) return 1;
    puts("PASS me1_io host: open/stat/read/pread/EOF/close");
    return 0;
}
