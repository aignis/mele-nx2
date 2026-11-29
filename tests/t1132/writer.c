// Use lift_session's actual write, retry, fsync and fallback implementation.
#include "lift_session.c"
void test_sinks(int primary, int backup) {
    fatal_fd = primary;
    emergency_fd = backup;
}
