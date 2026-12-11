#include "lift_session.h"
#include "t196_buffer_diag.h"
#include <cassert>
#include <chrono>
#include <cstdint>
#include <thread>

extern "C" void t290_memory_sample(uint64_t tick_ms);
extern "C" void t305_gc_record_evicted(uint64_t bytes);
extern "C" void t305_budget_register(uint64_t budget);
extern "C" void t305_vma_register(void* allocator, uint64_t(*query_fn)(void*));

static uint64_t fake_blocks = 123456789ull;
static uint64_t fake_vma_query(void* p) { return *static_cast<uint64_t*>(p); }

static uint64_t now_ms() {
    return (uint64_t)std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::steady_clock::now().time_since_epoch()).count();
}

int main(int argc, char** argv) {
    assert(argc == 2);
    assert(lift_session_reserve(argv[1], "00000000000000000000000000000305", 1, 2));
    // First tick BEFORE t196_init() and BEFORE VMA registration: must lazily open trace_fd.
    t290_memory_sample(now_ms());
    std::this_thread::sleep_for(std::chrono::seconds(1));

    // Register VMA, budget and simulate GC eviction.
    t196_init(); // idempotent check
    t305_vma_register(&fake_blocks, fake_vma_query);
    t305_budget_register(2147483648ull);
    t305_gc_record_evicted(4194304ull);
    t196_range(0, 64, 0, 64, 0, 64, 0, 64, 0, 0, 0, 1, 1);
    t196_lifetime("create", 1, 0x1000, 64, 1, 1, 0);
    t290_memory_sample(now_ms());
    std::this_thread::sleep_for(std::chrono::seconds(1));

    fake_blocks = 119262485ull;
    t305_gc_record_evicted(2097152ull);
    t290_memory_sample(now_ms());
    std::this_thread::sleep_for(std::chrono::seconds(1));
    t290_memory_sample(now_ms());
    return 0;
}
