#include <stdint.h>
#include <stdio.h>

uint8_t *guest;
int lift_arena_map(void) { return 0; }
long lift_arena_load_image(const char *path) { (void)path; return 0; }
void lift_arena_init_state(void) {}
void ctx_switch(void *from, void *to) { (void)from; (void)to; }
void *recomp_lookup_guest(uint64_t rip) { (void)rip; return 0; }
uint64_t call_guest_thread(uint64_t fn, uint64_t base, uint64_t sp, uint64_t fs, uint64_t arg) {
    (void)fn; (void)base; (void)sp; (void)fs; (void)arg; return 0;
}

void me1_threads_init(uint64_t tls_base);
void me1_time_yield(uint64_t value);
extern unsigned lift_thread_switches;

int main(void) {
    me1_threads_init(0);
    for (unsigned i = 0; i < 200; i++) me1_time_yield(0x12345678);
    if (lift_thread_switches != 0) return 1;
    puts("thread-time-yield: PASS");
    return 0;
}
