/* Alignment probe: every marker is committed before the next instruction executes. */
#include <fcntl.h>
#include <stdint.h>
#include <string.h>
#include <unistd.h>

static _Alignas(16) uint8_t buffer[32];
extern void test_ldapr_w(void *), test_stlr_w(void *), test_ldapr_x(void *);
extern void test_ldr_w(void *), test_str_w(void *), test_ldaddal_w(void *), test_ldr_barrier(void *);

static int mark(const char *tag) {
    int fd = open("sdmc:/align-test.partial", O_WRONLY | O_CREAT | O_APPEND, 0666);
    if (fd < 0) return -1;
    size_t len = strlen(tag);
    int ok = write(fd, tag, len) == (ssize_t)len && write(fd, "\n", 1) == 1;
    if (fsync(fd) != 0) ok = 0;
    if (close(fd) != 0) ok = 0;
    return ok ? 0 : -1;
}

#define RUN(name, op, ptr) do { \
    if (mark("AT_" name "_BEFORE")) return 1; \
    op(ptr); \
    if (mark("AT_" name "_OK")) return 1; \
} while (0)

int main(void) {
    int fd = open("sdmc:/align-test.partial", O_WRONLY | O_CREAT | O_TRUNC, 0666);
    if (fd < 0 || close(fd) != 0) return 1;
    RUN("LDAPRW_ALIGNED", test_ldapr_w, buffer);
    RUN("STLRW_ALIGNED", test_stlr_w, buffer);
    RUN("LDAPRW_PLUS1", test_ldapr_w, buffer + 1);
    RUN("STLRW_PLUS1", test_stlr_w, buffer + 1);
    RUN("LDAPRX_PLUS4", test_ldapr_x, buffer + 4);
    RUN("LDRW_PLUS1", test_ldr_w, buffer + 1);
    RUN("STRW_PLUS1", test_str_w, buffer + 1);
    RUN("LDADDALW_PLUS1", test_ldaddal_w, buffer + 1);
    RUN("LDR_DMB_PLUS1", test_ldr_barrier, buffer + 1);
    return 0;
}
