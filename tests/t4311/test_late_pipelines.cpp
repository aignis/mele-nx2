// SPDX-License-Identifier: GPL-2.0-or-later
#include "t8_late_pipelines.h"

#include <atomic>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <memory>
#include <thread>
#include <vector>

namespace {

using T8::LatePipeline;
using T8::LatePipelineCompiler;

void TestTwoWorkersConcurrency() {
    LatePipelineCompiler compiler;
    assert(compiler.WorkerCount() == 2);

    std::atomic<int> active{0};
    std::atomic<int> max_concurrent{0};
    std::atomic<bool> release{false};

    auto p1 = std::make_shared<LatePipeline>();
    auto p2 = std::make_shared<LatePipeline>();

    auto job = [&](LatePipeline::NativeHandle handle) {
        return [&, handle]() -> LatePipeline::NativeHandle {
            const int cur = active.fetch_add(1, std::memory_order_acq_rel) + 1;
            int prev = max_concurrent.load(std::memory_order_relaxed);
            while (cur > prev && !max_concurrent.compare_exchange_weak(prev, cur)) {
            }
            const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(2);
            while (active.load(std::memory_order_acquire) < 2 &&
                   std::chrono::steady_clock::now() < deadline) {
                std::this_thread::yield();
            }
            while (!release.load(std::memory_order_acquire) &&
                   std::chrono::steady_clock::now() < deadline) {
                std::this_thread::yield();
            }
            return handle;
        };
    };

    compiler.Submit(p1, job(0x101));
    compiler.Submit(p2, job(0x202));

    const auto deadline = std::chrono::steady_clock::now() + std::chrono::seconds(2);
    while (max_concurrent.load(std::memory_order_acquire) < 2 &&
           std::chrono::steady_clock::now() < deadline) {
        std::this_thread::yield();
    }
    release.store(true, std::memory_order_release);

    assert(max_concurrent.load(std::memory_order_acquire) == 2);
    assert(p1->WaitLate() == 0x101);
    assert(p2->WaitLate() == 0x202);
}

void TestWaitLateBeforeAndAfterCompletion() {
    LatePipelineCompiler compiler;

    // WaitLate() before completion blocks until worker finishes.
    std::atomic<bool> allow_finish{false};
    auto p_slow = std::make_shared<LatePipeline>();
    compiler.Submit(p_slow, [&]() -> LatePipeline::NativeHandle {
        while (!allow_finish.load(std::memory_order_acquire)) {
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        return 0xCAFEBABEULL;
    });

    assert(!p_slow->Done());
    std::atomic<LatePipeline::NativeHandle> waited_handle{0};
    std::thread waiter([&] { waited_handle.store(p_slow->WaitLate(), std::memory_order_release); });

    std::this_thread::sleep_for(std::chrono::milliseconds(15));
    assert(waited_handle.load(std::memory_order_acquire) == 0);
    allow_finish.store(true, std::memory_order_release);
    waiter.join();

    assert(waited_handle.load(std::memory_order_acquire) == 0xCAFEBABEULL);
    assert(p_slow->Done());
    assert(p_slow->Usable());
    assert(!p_slow->Failed());

    // WaitLate() after completion returns immediately.
    assert(p_slow->WaitLate() == 0xCAFEBABEULL);
    assert(p_slow->WaitLateAs<void*>() == reinterpret_cast<void*>(0xCAFEBABEULL));
}

void TestCompilationFailure() {
    LatePipelineCompiler compiler;

    auto p_zero = std::make_shared<LatePipeline>();
    auto p_null_fn = std::make_shared<LatePipeline>();

    compiler.Submit(p_zero, []() -> LatePipeline::NativeHandle { return 0; });
    compiler.Submit(p_null_fn, nullptr);

    assert(p_zero->WaitLate() == 0);
    assert(p_zero->Done());
    assert(p_zero->Failed());
    assert(!p_zero->Usable());

    assert(p_null_fn->WaitLate() == 0);
    assert(p_null_fn->Done());
    assert(p_null_fn->Failed());
    assert(!p_null_fn->Usable());
}

void TestRegisterCompleted() {
    LatePipelineCompiler compiler;

    std::atomic<bool> gate{false};
    auto p_fast = std::make_shared<LatePipeline>();
    auto p_gated = std::make_shared<LatePipeline>();

    int fast_cb = 0;
    int gated_cb = 0;
    compiler.TrackPending(p_fast, [&](const LatePipeline& lp) {
        assert(lp.Usable());
        assert(lp.Native() == 0x1111);
        ++fast_cb;
    });
    compiler.TrackPending(p_gated, [&](const LatePipeline& lp) {
        assert(lp.Failed());
        assert(lp.Native() == 0);
        ++gated_cb;
    });

    compiler.Submit(p_fast, []() -> LatePipeline::NativeHandle { return 0x1111; });
    assert(p_fast->WaitLate() == 0x1111);

    const std::size_t drained1 = compiler.RegisterCompleted();
    assert(drained1 == 1);
    assert(fast_cb == 1);
    assert(gated_cb == 0);
    assert(compiler.PendingCount() == 1);

    compiler.Submit(p_gated, [&]() -> LatePipeline::NativeHandle {
        while (!gate.load(std::memory_order_acquire)) {
            std::this_thread::yield();
        }
        return 0;
    });
    gate.store(true, std::memory_order_release);
    assert(p_gated->WaitLate() == 0);

    const std::size_t drained2 = compiler.RegisterCompleted();
    assert(drained2 == 1);
    assert(gated_cb == 1);
    assert(compiler.PendingCount() == 0);
}

void TestCleanShutdownAndPostShutdownSubmit() {
    std::vector<std::shared_ptr<LatePipeline>> pipes;
    {
        LatePipelineCompiler compiler;
        for (int i = 0; i < 8; ++i) {
            auto p = std::make_shared<LatePipeline>();
            pipes.push_back(p);
            compiler.Submit(p, [i]() -> LatePipeline::NativeHandle {
                std::this_thread::sleep_for(std::chrono::milliseconds(2));
                return static_cast<LatePipeline::NativeHandle>(0xA000 + i);
            });
        }
    } // Destructor drains all queued jobs and joins workers cleanly.

    for (std::size_t i = 0; i < pipes.size(); ++i) {
        assert(pipes[i]->Done());
        assert(pipes[i]->Usable());
        assert(pipes[i]->WaitLate() == static_cast<LatePipeline::NativeHandle>(0xA000 + i));
    }

    LatePipelineCompiler compiler;
    compiler.Shutdown();
    compiler.Shutdown(); // Idempotent.
    auto p_after = std::make_shared<LatePipeline>();
    compiler.Submit(p_after, []() -> LatePipeline::NativeHandle { return 0x9999; });
    assert(p_after->Done());
    assert(p_after->Failed());
    assert(p_after->WaitLate() == 0);
}

} // namespace

int main() {
    TestTwoWorkersConcurrency();
    TestWaitLateBeforeAndAfterCompletion();
    TestCompilationFailure();
    TestRegisterCompleted();
    TestCleanShutdownAndPostShutdownSubmit();
    std::printf("t4311_late_pipelines: ALL PASSED\n");
    return 0;
}
