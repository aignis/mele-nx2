// T4098 host test: publication watermark prefix of T2004::Queue.
//
// 1) Four batches, watermark taken after the second (G in the middle): only the
//    FIFO prefix with generation <= G is returned.
// 2) Directed case "a submit after the flip is not waited": batches enqueued
//    after G never enter the prefix the worker waits.
// 3) UINT64_MAX is exactly the old PendingTickets() behaviour (EARLY_FLIP=0 path).
#include "t2004_owned_submit.h"

#include <cassert>
#include <cstdio>
#include <cstdint>
#include <vector>

struct FakeGpu {
    struct Span { const uint32_t *words; uint32_t dwords; };
    struct CmdBuffer { Span dcb, ccb; };
    uint64_t next = 1;
    bool complete = false;
    uint64_t SubmitOwnedGfx(const std::vector<CmdBuffer> &, bool &published) {
        published = true;
        return next++;
    }
    bool IsSubmitComplete(uint64_t) { return complete; }
    bool WaitSubmitTicket(uint64_t) { return true; }
};

/* The queue links the joint-capture hook from lift_joint_capture.c; the test only
 * needs the admission notification to be a no-op. */
extern "C" void lift_joint_admit(uint64_t) {}

static uint32_t g_words[64];

static void submit(T2004::Queue<FakeGpu> &q, FakeGpu &gpu, bool &faulted, uint64_t addr) {
    LiftVcSpan dcb{addr, g_words, 1};
    q.Enqueue(gpu, faulted, &dcb, 1, nullptr, 0, T2004::CaptureCopy, T2004::ReleaseCopy,
              nullptr, [](uint64_t, size_t) { return true; });
}

int main() {
    using Q = T2004::Queue<FakeGpu>;
    T2004::publication_generation.store(0, std::memory_order_relaxed);
    Q q;
    FakeGpu gpu;
    bool faulted = false;

    // Two batches published before the flip; the guest admits the flip here.
    submit(q, gpu, faulted, 0x1000);
    submit(q, gpu, faulted, 0x2000);
    assert(Q::Generation() == 2);
    const uint64_t G = Q::Generation();

    // Two more batches after the flip (the work the early flip overlaps).
    submit(q, gpu, faulted, 0x3000);
    submit(q, gpu, faulted, 0x4000);
    assert(Q::Generation() == 4);
    assert(Q::Generation() == G + 2);

    const auto all = q.PendingTickets();
    assert(all.size() == 4);
    const auto through = q.PendingTicketsThrough(G);
    printf("prefix G=%llu through=%zu all=%zu tickets=%llu,%llu,%llu,%llu\n",
           (unsigned long long)G, through.size(), all.size(),
           (unsigned long long)all[0], (unsigned long long)all[1],
           (unsigned long long)all[2], (unsigned long long)all[3]);
    assert(through.size() == 2);
    assert(through[0] == all[0] && through[1] == all[1]);
    // Directed: the post-flip submits are pending but must not be waited.
    assert(through[0] != all[2] && through[1] != all[2]);
    assert(through[0] != all[3] && through[1] != all[3]);

    assert(q.PendingTicketsThrough(0).empty());
    assert(q.PendingTicketsThrough(1).size() == 1);
    assert(q.PendingTicketsThrough(3).size() == 3);
    auto sentinel = q.PendingTicketsThrough(UINT64_MAX);
    assert(sentinel == all);   // EARLY_FLIP=0: same set as the old PendingTickets()
    assert(q.HasTicketsThrough(G));
    assert(!q.HasTicketsThrough(0));

    gpu.complete = true;
    q.Retire(gpu);
    assert(q.empty());
    assert(!q.HasTicketsThrough(G));

    printf("PASS test_publication_prefix\n");
    return 0;
}
