// SPDX-License-Identifier: GPL-2.0-or-later
// The runner inserts the generated production GetComputePipeline body below.
#include "t8_compute_checkpoint.h"
#include <assert.h>
#include <errno.h>
#include <signal.h>
#include <string.h>
#include <unistd.h>
extern "C" {
#include "lift_session.h"
ssize_t __real_write(int, const void*, size_t);
int __real_fsync(int);
}
static const char* mode;
static unsigned checkpoints, synced, attempts;
static bool pending;
extern "C" ssize_t __wrap_write(int fd, const void* data, size_t n) {
    if (n >= 10 && !memcmp(data, "T8_COMPUTE", 10)) {
        pending = true;
        if (!strcmp(mode, "write_error")) { errno = EIO; return -1; }
        if (!strcmp(mode, "short_eintr") && attempts++ == 0) { errno = EINTR; return -1; }
        ++checkpoints;
        if (!strcmp(mode, "short_eintr")) n = 11;
    }
    return __real_write(fd, data, n);
}
extern "C" int __wrap_fsync(int fd) {
    if (pending) {
        if (!strcmp(mode, "sync_error")) { errno = EIO; return -1; }
        const int rc = __real_fsync(fd);
        if (!rc) { ++synced; pending = false; }
        return rc;
    }
    return __real_fsync(fd);
}
struct ComputePipeline { struct SerializationSupport {}; };
static ComputePipeline real_pipeline;
static unsigned constructed, registered;
static unsigned long long test_hash = 0x932923548f1ULL;
static bool is_new = true;
static ComputePipeline* construct() {
    assert(synced == (test_hash == 0x932923548f1ULL ? 1U : 0U));
    ++constructed;
    if (!strcmp(mode, "stop_construct")) _exit(71);
    if (!strcmp(mode, "kill_construct")) kill(getpid(), SIGKILL);
    if (!strcmp(mode, "hang_construct")) for (;;) pause();
    return &real_pipeline;
}
struct Ptr { ComputePipeline* ptr = &real_pipeline; ComputePipeline* get() const { return ptr; } };
namespace std {
template<class T> struct hash { unsigned long long operator()(const T&) const { return test_hash; } };
template<class T, class... Args> Ptr make_unique(Args&&...) { return {construct()}; }
}
struct ComputePipelineKey {};
struct Node { Ptr second; };
static Node node;
struct Iter { Node* operator->() const { return &node; } Ptr& value() const { return node.second; } };
struct Pair { Iter it; bool is_new; };
struct Pipelines { Pair try_emplace(ComputePipelineKey) { return {{}, is_new}; } };
struct Settings { bool IsShaderCollect() const { return true; } } EmulatorSettings;
struct Related { void emplace_back(ComputePipelineKey) {} };
#define LOG_INFO(...) ((void)0)
class PipelineCache {
public:
    const ComputePipeline* GetComputePipeline();
    bool RefreshComputeKey() { return strcmp(mode, "refresh_false") != 0; }
    void RegisterPipelineData(ComputePipelineKey, ComputePipeline::SerializationSupport&) {
        assert(synced == (test_hash == 0x932923548f1ULL ? 1U : 0U));
        ++registered;
        if (!strcmp(mode, "stop_register")) _exit(72);
    }
    ComputePipelineKey compute_key;
    Pipelines compute_pipelines;
    int instance{}, scheduler{}, desc_heap{}, profile{}, value{}, *pipeline_cache = &value;
    int* infos[1]{&value}; int modules[1]{};
    unsigned num_new_pipelines{};
    Related module_related_pipelines[1];
};
// GENERATED_METHOD
int main(int argc, char** argv) {
    assert(argc == 3); mode = argv[1];
    assert(lift_session_start("session.partial", "0123456789abcdef0123456789abcdef", 1, strtoull(argv[2], nullptr, 10)));
    assert(lift_session_attach_fatal("fatal.log"));
    if (!strcmp(mode, "other_hash")) test_hash = 7;
    if (!strcmp(mode, "cache_hit")) is_new = false;
    PipelineCache cache;
    const auto* result = cache.GetComputePipeline();
    if (!strcmp(mode, "refresh_false")) { assert(!result && !constructed && !synced); _exit(0); }
    assert(result == &real_pipeline);
    if (!strcmp(mode, "cache_hit")) assert(!constructed && !synced);
    else {
        assert(constructed == 1 && registered == 1 && cache.num_new_pipelines == 1);
        assert(synced == (test_hash == 7 ? 0U : 2U));
    }
    if (!strcmp(mode, "duplicate")) {
        is_new = false;
        assert(cache.GetComputePipeline() == result && synced == 2);
    }
    // No session_end, stdio flush or exception/exit handler is run.
    _exit(0);
}
