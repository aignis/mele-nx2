/* Controlled bank for the ported sample telemetry sink (T24). */
#include "lift_session.h"
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static unsigned sample_index;
static int source(char *out, size_t cap, void *unused) {
    (void)unused;
    unsigned frames = 100u + 200u * sample_index;
    unsigned long long f_ns = 5000000ull + 1000000ull * sample_index;
    sample_index++;
    return snprintf(out, cap,
                    "PROFILE valid=1 frames=%u F_ns=%llu R_ns=%llu scan_ns=1 upload_ns=2 drain_ns=3 finish_ns=4",
                    frames, f_ns, f_ns / 2);
}
int main(int argc, char **argv) {
    if (argc != 3) return 90;
    int attach = strcmp(argv[2], "no-attach") != 0;
    if (!lift_session_start("t24.partial", "0123456789abcdef0123456789abcdef", 0x1111, 0x2222)) return 91;
    if (attach && !lift_session_attach_path(argv[1])) return 92;
    lift_profile_register(source, 0);
    int first = lift_profile_sample(1000, 0);
    int second = lift_profile_sample(2000, 0);
    if (attach && !(first == 1 && second == 1)) return 93;
    if (!attach && (first != 0 || second != 0)) return 94;
    return 0;
}
