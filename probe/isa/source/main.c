/* ISA probe: each marker is committed before executing the following test. */
#include <fcntl.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

static _Alignas(16) uint8_t buffer[32];
extern void test_cfinv(void *), test_rmif(void *), test_setf8(void *), test_setf16(void *);
extern void test_axflag(void *), test_xaflag(void *), test_compare_pattern(void *);

static int mark(const char *tag) {
    int fd = open("sdmc:/isa-test.partial", O_WRONLY | O_CREAT | O_APPEND, 0666);
    if (fd < 0) return -1;
    size_t len = strlen(tag);
    int ok = write(fd, tag, len) == (ssize_t)len && write(fd, "\n", 1) == 1;
    if (fsync(fd) != 0) ok = 0;
    if (close(fd) != 0) ok = 0;
    return ok ? 0 : -1;
}

#define RUN(name, op, ptr) do { \
    if (mark("IS_" name "_BEFORE")) return 1; \
    op(ptr); \
    if (mark("IS_" name "_OK")) return 1; \
} while (0)

int main(void) {
    int fd = open("sdmc:/isa-test.partial", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (fd < 0 || close(fd) != 0) return 1;
    RUN("CFINV", test_cfinv, buffer);
    RUN("RMIF", test_rmif, buffer);
    RUN("SETF8", test_setf8, buffer);
    RUN("SETF16", test_setf16, buffer);
    RUN("AXFLAG", test_axflag, buffer);
    RUN("XAFLAG", test_xaflag, buffer);
    RUN("FCMP_PATTERN", test_compare_pattern, buffer);
    return 0;
}
