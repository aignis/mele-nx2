#include "t1141_wait.h"
#include <cassert>
#include <cstring>
#include <fcntl.h>
#include <unistd.h>

extern "C" void test_sinks(int, int);
extern "C" int lift_session_fatal_write(const char*, unsigned long);

// Each invocation is a fresh process. Python reads the real preopened writer's file.
int main(int argc, char** argv) {
    assert(argc == 4);
    int fd = open(argv[1], O_WRONLY | O_CREAT | O_APPEND, 0600);
    assert(fd >= 0);
    test_sinks(fd, -1);
    unsigned target = std::atoi(argv[2]);
    auto injecting = [&](unsigned p,const char* mode) {
        return p == target && !std::strcmp(argv[3], mode);
    };
    auto id = T1141::Next();
    for (unsigned p = 1; p <= 3; ++p) {
        if (p > 1) assert(T1141::durable_success.load() == ((id << 2) | (p-1)));
        T1141::Drain(id, T1141::Phase(p),
            [&](const char* line, size_t n) {
                if (strstr(line,"event=returned")) {
                    assert((T1141::last_result.load() >> 32) == ((id << 2) | p));
                    if (injecting(p,"before_sync")) _exit(19);
                    if (injecting(p,"sink_failure")) return 0;
                }
                return lift_session_fatal_write(line,n);
            },
            [&] { if (injecting(p,"submit_hang")) _exit(19); return p+100; },
            [&](uint64_t tick) {
                assert(tick == p+100);
                if (injecting(p,"wait_hang")) _exit(19);
                return injecting(p,"lost") ? -4 : 0;
            },
            [&](const char* site, int32_t rc) {
                assert((injecting(p,"lost") && !strcmp(site,"vkWaitSemaphores") && rc == -4) ||
                       (injecting(p,"sink_failure") && rc == -1));
                _exit(19);
            });
        if (injecting(p,"after_sync")) _exit(19);
    }
}
