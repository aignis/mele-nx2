#pragma once

// Exclusive worker CPU and wall intervals. Storage and output belong to the caller.
enum class WorkPhase { Other, Parse, Shaders, Hash, Detile, Resources, Pipeline, Commands, Submit, Wait, Cleanup, Count };
struct WorkClock { uint64_t wall, cpu; };
inline WorkClock work_clock() {
    const auto wall = std::chrono::steady_clock::now().time_since_epoch();
    uint64_t cpu = 0;
#if defined(_WIN32)
    FILETIME created{}, exited{}, kernel{}, user{};
    if (!GetThreadTimes(GetCurrentThread(), &created, &exited, &kernel, &user))
        throw std::runtime_error("GetThreadTimes failed");
    cpu = ((uint64_t(kernel.dwHighDateTime) << 32 | kernel.dwLowDateTime) +
           (uint64_t(user.dwHighDateTime) << 32 | user.dwLowDateTime)) * 100;
#elif !defined(__SWITCH__)
    timespec time{};
    clock_gettime(CLOCK_THREAD_CPUTIME_ID, &time);
    cpu = uint64_t(time.tv_sec) * 1000000000 + time.tv_nsec;
#endif
    return {uint64_t(std::chrono::duration_cast<std::chrono::nanoseconds>(wall).count()), cpu};
}
struct WorkProfile {
    WorkClock phases[static_cast<size_t>(WorkPhase::Count)]{};
    WorkClock previous = work_clock();
    WorkPhase active = WorkPhase::Other;
    void change(WorkPhase next) {
        const WorkClock now = work_clock();
        auto& elapsed = phases[static_cast<size_t>(active)];
        elapsed.wall += now.wall - previous.wall;
        elapsed.cpu += now.cpu - previous.cpu;
        previous = now;
        active = next;
    }
};
inline WorkProfile* g_work_profile = nullptr;
struct WorkScope {
    WorkProfile* profile = g_work_profile;
    WorkPhase previous{};
    explicit WorkScope(WorkPhase phase) {
        if (profile) { previous = profile->active; profile->change(phase); }
    }
    ~WorkScope() { if (profile) profile->change(previous); }
};
inline void work_phase_mark(const char* phase) {
    if (!g_work_profile) return;
    WorkPhase next = WorkPhase::Resources;
    if (std::strstr(phase, "shaders")) next = WorkPhase::Shaders;
    if (std::strstr(phase, "state") || std::strstr(phase, "dwords") ||
        std::strstr(phase, "process_dcb") || std::strstr(phase, "summary")) next = WorkPhase::Parse;
    g_work_profile->change(next);
}
