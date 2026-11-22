#include <switch.h>
#include <stdio.h>
#include <string.h>
#include "lift_cpu_fault.h"

extern void _recomp_unsupported_instruction(uint64_t, uint64_t, const char *);
extern void _recomp_vaeskeygenassist(void);
extern unsigned test_pause_state(void);

void lift_cpu_fault_notify(const LiftCpuFault *fault) {
    LiftCpuFault copy = {0};
    int ok = lift_cpu_fault_snapshot(&copy) && !memcmp(&copy, fault, sizeof copy);
    FILE *f = fopen("sdmc:/cpu-fault.bin", "wb");
    if (f) { ok &= fwrite(&copy, 1, sizeof copy, f) == sizeof copy; ok &= fclose(f) == 0; }
    else ok = 0;
    f = fopen("sdmc:/incident.txt", "w");
    if (f) {
        fprintf(f, "CPU_FAULT_RAM_%s DIAG=0 kind=%u site=%llx function=%llx host_return=%llx helper=%s message=%s truncated=%u/%u\n",
                ok ? "PASS" : "FAIL", copy.kind, (unsigned long long)copy.site,
                (unsigned long long)copy.function, (unsigned long long)copy.host_return,
                copy.helper, copy.message, copy.helper_truncated, copy.message_truncated);
        fclose(f);
    }
}

int main(void) {
    char mode = 'u';
    FILE *f = fopen("sdmc:/mode.txt", "r");
    if (f) { mode = fgetc(f); fclose(f); }
    unsigned pause = test_pause_state();
    f = fopen("sdmc:/before.txt", "w");
    if (!f) return 2;
    fprintf(f, "PAUSE_%s preserved=GPR/SIMD/NZCV/FPCR/FPSR mode=%c\n", pause ? "FAIL" : "PASS", mode);
    fclose(f);
    if (pause) return 3;
    if (mode == 'h') _recomp_vaeskeygenassist();
    else _recomp_unsupported_instruction(0x123456789abcdef0ULL, 0x1122334455667788ULL, "directed unsupported instruction");
    // A returning stub creates this sentinel, so success requires its absence.
    f = fopen("sdmc:/RETURNED-FAIL.txt", "w");
    if (f) { fputs("CPU FAILURE RETURNED\n", f); fclose(f); }
    return 4;
}
