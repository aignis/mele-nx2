/* Test-only linker wrapper: record real open results, preserving errno. */
#include <errno.h>
#include <fcntl.h>
#include <pthread.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/stat.h>
#include <unistd.h>
static pthread_once_t once = PTHREAD_ONCE_INIT;
static int log_fd = -1;
static _Atomic unsigned count;
extern int __real_open(const char *, int, ...);
static void start(void) { log_fd = __real_open("resource-opens.tsv", O_CREAT|O_WRONLY|O_TRUNC, 0600); }
int __wrap_open(const char *path, int flags, ...) {
    mode_t mode = 0;
    if (flags & O_CREAT) { va_list ap; va_start(ap, flags); mode = va_arg(ap, int); va_end(ap); }
    int fd = __real_open(path, flags, mode), saved = errno;
    pthread_once(&once, start);
    struct stat st = {0};
    if (fd >= 0) fstat(fd, &st);
    unsigned n = atomic_fetch_add(&count, 1);
    char row[2048];
    int len = snprintf(row, sizeof row, "%d\t%llu\t%llu\t%llu\t%s\n", fd < 0 ? -saved : 0,
        (unsigned long long)st.st_dev, (unsigned long long)st.st_ino,
        (unsigned long long)st.st_size, path);
    if (log_fd >= 0 && n < 100000 && len > 0 && len < sizeof row) write(log_fd, row, len);
    else if (log_fd >= 0) write(log_fd, "OVERFLOW\n", 9);
    errno = saved;
    return fd;
}
