/* Mini ELF imports on the existing lifted guest arena and call/dispatch bridges. */
#include <stdint.h>
#include "hle_call.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef MINI_NATIVE
#include <unistd.h>
#include <sys/syscall.h>
extern void me1_threads_init(uint64_t);
extern int me1_native_threads_enabled(void);
#endif
#include "lift_guest_arena.h"
#ifdef __SWITCH__
#include <switch.h>
#endif

#ifndef MINI_ENTRY
#error MINI_ENTRY must name the lifted ELF entry
#endif
#ifndef MINI_NAME
#error MINI_NAME must name this test
#endif
extern void MINI_ENTRY(void);
extern uint64_t call_guest_prologue(void *, uint64_t, uint64_t, uint64_t, uint64_t, uint64_t);
uint8_t *guest;
#ifdef MINI_SYNC
extern uint64_t hle_dispatch(const char *name, const uint64_t *args);
#endif
#ifdef __SWITCH__
int lift_early_mark(const char *tag) {
    FILE *f = fopen("sdmc:/mini-" MINI_NAME ".partial", "a");
    if (!f) return 0;
    int ok = fprintf(f, "%s\n", tag) >= 0;
    if (fflush(f)) ok = 0;
    if (fclose(f)) ok = 0;
    return ok;
}
#endif

/* The unmodified bare dispatcher passes this return value straight to lookup. */
uint64_t me1_diag_block(uint64_t block) { return block; }
void recomp_note_target(uint64_t rip, unsigned long calls) { (void)rip; (void)calls; }
void me1_dispatch_external_c(uint64_t rip, uint64_t sp, LiftHleCall *call) {
    (void)call;
    fprintf(stderr, "MINI_UNMAPPED rip=%llx sp=%llx\n", (unsigned long long)rip, (unsigned long long)sp);
    exit(90);
}
void host_shim_hit(const void *shim, uint64_t site, LiftHleCall *call) {
    (void)site;
    uintptr_t id = (uintptr_t)shim;
    if (id == 2) { fflush(stdout); exit((int)call->args[5]); }
#ifdef MINI_SYNC
    static const char *const sync_names[] = { "scePthreadCreate", "scePthreadJoin", "scePthreadMutexLock",
        "scePthreadMutexUnlock", "scePthreadCondWait", "scePthreadCondSignal" };
    if (id >= 3 && id < 3 + sizeof(sync_names) / sizeof(sync_names[0])) {
        uint64_t args[38];
        memcpy(args, call->args, sizeof args);
        call->result.value = hle_dispatch(sync_names[id - 3], args);
        return;
    }
#endif
    if (id != 1 || call->args[5] >= LIFT_GUEST_SIZE) {
        fprintf(stderr, "MINI_BAD_IMPORT id=%llu\n", (unsigned long long)id); exit(91);
    }
#ifdef MINI_NATIVE
    fprintf(stderr, "MINI_NATIVE_MARK tid=%ld offset=%llx\n", syscall(SYS_gettid), (unsigned long long)call->args[5]);
#endif
    uint64_t off = call->args[5], max = LIFT_GUEST_SIZE - off;
    size_t n = 0;
    while (n < max && n < 1024 && guest[off + n]) n++;
    if (n == max || n == 1024) { fprintf(stderr, "MINI_BAD_STRING\n"); exit(92); }
#ifdef __SWITCH__
    FILE *f = fopen("sdmc:/mini-" MINI_NAME ".partial", "a");
    if (!f) exit(93);
    if (fwrite(guest + off, 1, n, f) != n || fputc('\n', f) == EOF || fflush(f) || fclose(f)) exit(94);
#else
    if (fwrite(guest + off, 1, n, stdout) != n || fputc('\n', stdout) == EOF || fflush(stdout)) exit(94);
#endif
    call->result.value = 0;
}

int main(int argc, char **argv) {
#ifdef __SWITCH__
    (void)argc; (void)argv;
    if (R_FAILED(romfsInit())) return 6;
    const char *image = "romfs:/guest_image.bin";
    FILE *f = fopen("sdmc:/mini-" MINI_NAME ".partial", "w");
    if (!f || fclose(f)) return 1;
#else
    if (argc != 2) return 2;
    const char *image = argv[1];
#endif
    if (lift_arena_map()) return 3;
    if (lift_arena_load_image(image) < 0) return 4;
    lift_arena_init_state();
#ifdef MINI_NATIVE
    me1_threads_init(LIFT_TLS_OFF);
    fprintf(stderr,"MINI_NATIVE_MAIN tid=%ld enabled=%d\n",syscall(SYS_gettid),me1_native_threads_enabled());
    if (!me1_native_threads_enabled()) return 96;
#endif
    (void)call_guest_prologue((void *)&MINI_ENTRY, (uint64_t)(uintptr_t)guest,
                              LIFT_STACK_OFF, LIFT_TLS_OFF, LIFT_ARGS_OFF, LIFT_ARGS_OFF + 0x40);
    fprintf(stderr, "MINI_UNEXPECTED_RETURN\n");
    return 5;
}
