/* Restart after a fault: a durable BEFORE record skips the failed case. */
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>

static _Alignas(16) uint8_t area[16];
extern void load16(void *, uint64_t), load32(void *, uint64_t), load64(void *, uint64_t);
extern void store16(void *, uint64_t), store32(void *, uint64_t), store64(void *, uint64_t);
typedef void (*op_fn)(void *, uint64_t);
struct operation { const char *name; unsigned width; op_fn fn; };
static const struct operation ops[] = {
    {"ldaprh", 2, load16}, {"stlrh", 2, store16},
    {"ldapr_w", 4, load32}, {"stlr_w", 4, store32},
    {"ldapr_x", 8, load64}, {"stlr_x", 8, store64},
};
static int record(int fd, unsigned id, const char *phase, const struct operation *op, unsigned offset) {
    char line[128];
    int n = snprintf(line, sizeof line, "%s %u %s width=%u offset=%u\n", phase, id, op->name, op->width * 8, offset);
    return n > 0 && (size_t)n < sizeof line && write(fd, line, n) == n && fsync(fd) == 0 ? 0 : -1;
}
int main(void) {
    (void)mkdir("sdmc:/me1", 0777);
    int fd = open("sdmc:/me1/lse2-probe.log", O_CREAT | O_RDWR, 0666);
    if (fd < 0) return 1;
    /* Read existing records with the same descriptor; only complete BEFORE lines count. */
    char c, line[128]; size_t used = 0; unsigned next = 0;
    while (read(fd, &c, 1) == 1) {
        if (c == '\n') {
            line[used] = 0; unsigned id;
            if (sscanf(line, "BEFORE %u ", &id) == 1 && id == next) ++next;
            used = 0;
        } else if (used + 1 < sizeof line) line[used++] = c;
        else { close(fd); return 1; }
    }
    if (used || lseek(fd, 0, SEEK_END) < 0) { close(fd); return 1; }
    unsigned id = 0;
    for (unsigned phase = 0; phase < 2; ++phase) {
        for (unsigned i = 0; i < sizeof ops / sizeof ops[0]; ++i) {
            const struct operation *op = &ops[i];
            for (unsigned offset = phase ? 1 : 0; offset + op->width <= sizeof area; offset += phase ? 2 : 16) {
                if (id++ < next) continue;
                memset(area, 0x5a, sizeof area);
                if (record(fd, id - 1, "BEFORE", op, offset)) { close(fd); return 1; }
                op->fn(area + offset, UINT64_C(0x123456789abcdef0));
                if (record(fd, id - 1, "AFTER", op, offset)) { close(fd); return 1; }
            }
        }
    }
    if (write(fd, "DONE\n", 5) != 5 || fsync(fd)) { close(fd); return 1; }
    return close(fd) != 0;
}
