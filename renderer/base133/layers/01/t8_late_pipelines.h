// SPDX-License-Identifier: GPL-2.0-or-later
// Adapted from cpypwn/bloodborne-ounce (commit 5e5806c, GPL-2.0-or-later):
//   renderer/shadps4/video_core/renderer_backend/pipeline.h (LatePipeline)
//   renderer/shadps4/video_core/renderer_vulkan/vk_pipeline_cache.cpp (PipelineCompiler, RegisterLatePipelines)
//   renderer/shadps4/video_core/renderer_vulkan/vk_command_recorder.cpp (WaitLate)
#pragma once

#include <algorithm>
#include <atomic>
#include <cstddef>
#include <cstdint>
#include <condition_variable>
#include <deque>
#include <functional>
#include <memory>
#include <mutex>
#include <thread>
#include <type_traits>
#include <utility>
#include <vector>

#ifdef __SWITCH__
#include <pthread.h>
using t8_libnx_u128 = __uint128_t;
using t8_libnx_s128 = __int128_t;
#define u128 t8_libnx_u128
#define s128 t8_libnx_s128
#include <switch.h>
#undef u128
#undef s128
#endif

namespace T8 {

/// Synchronization primitive for a graphics pipeline compiled on a background worker.
/// Draws that reference this pipeline block in WaitLate() by default instead of skipping.
class LatePipeline {
public:
    using NativeHandle = std::uint64_t;

    enum class State : std::uint32_t {
        Compiling = 0,
        Compiled = 1,
        Failed = 2,
    };

    LatePipeline() = default;
    LatePipeline(const LatePipeline&) = delete;
    LatePipeline& operator=(const LatePipeline&) = delete;

    [[nodiscard]] NativeHandle Native() const noexcept {
        return native_.load(std::memory_order_acquire);
    }

    [[nodiscard]] bool Done() const noexcept {
        return state_.load(std::memory_order_acquire) != static_cast<std::uint32_t>(State::Compiling);
    }

    [[nodiscard]] bool Failed() const noexcept {
        return state_.load(std::memory_order_acquire) == static_cast<std::uint32_t>(State::Failed);
    }

    [[nodiscard]] bool Usable() const noexcept {
        return state_.load(std::memory_order_acquire) == static_cast<std::uint32_t>(State::Compiled) &&
               native_.load(std::memory_order_acquire) != 0;
    }

    /// Blocks until compilation finishes; returns the native handle, or 0 on failure.
    [[nodiscard]] NativeHandle WaitLate() const noexcept {
        for (std::uint32_t now = state_.load(std::memory_order_acquire);
             now == static_cast<std::uint32_t>(State::Compiling);
             now = state_.load(std::memory_order_acquire)) {
            state_.wait(now, std::memory_order_acquire);
        }
        return native_.load(std::memory_order_acquire);
    }

    /// Typed convenience wrapper (e.g. VkPipeline) over WaitLate().
    template <typename HandleT>
    [[nodiscard]] HandleT WaitLateAs() const noexcept {
        const NativeHandle raw = WaitLate();
        if constexpr (std::is_pointer_v<HandleT>) {
            return reinterpret_cast<HandleT>(static_cast<std::uintptr_t>(raw));
        } else {
            return static_cast<HandleT>(raw);
        }
    }

    /// Publishes the compilation result once and wakes any waiting threads.
    void Finish(NativeHandle handle, bool ok = true) noexcept {
        const bool compiled = ok && handle != 0;
        native_.store(compiled ? handle : 0, std::memory_order_release);
        state_.store(static_cast<std::uint32_t>(compiled ? State::Compiled : State::Failed),
                     std::memory_order_release);
        state_.notify_all();
    }

    void Fail() noexcept {
        Finish(0, false);
    }

private:
    std::atomic<NativeHandle> native_{0};
    std::atomic<std::uint32_t> state_{static_cast<std::uint32_t>(State::Compiling)};
};

/// Background worker pool for late pipeline compilation with Switch core-mask/stack support
/// and deferred completion draining via RegisterCompleted().
class LatePipelineCompiler {
public:
    static constexpr std::size_t kDefaultWorkers = 2;
    static constexpr std::size_t kMinSwitchStackSize = 4u * 1024u * 1024u;
    static constexpr std::uint64_t kDefaultCoreMask = (1ULL << 4) | (1ULL << 5);

    struct Config {
        std::size_t worker_count = kDefaultWorkers;
        std::size_t stack_size = kMinSwitchStackSize;
        bool enable_affinity = true;
        std::uint64_t core_mask = kDefaultCoreMask;
        bool low_priority = true;
        std::int32_t thread_priority = 0x3b;
    };

    LatePipelineCompiler() : LatePipelineCompiler(Config{}) {}

    explicit LatePipelineCompiler(Config config) : config_(config) {
        if (config_.worker_count == 0) {
            config_.worker_count = 1;
        }
        if (config_.stack_size < kMinSwitchStackSize) {
            config_.stack_size = kMinSwitchStackSize;
        }
        StartWorkers();
    }

    ~LatePipelineCompiler() {
        Shutdown();
    }

    LatePipelineCompiler(const LatePipelineCompiler&) = delete;
    LatePipelineCompiler& operator=(const LatePipelineCompiler&) = delete;
    LatePipelineCompiler(LatePipelineCompiler&&) = delete;
    LatePipelineCompiler& operator=(LatePipelineCompiler&&) = delete;

    /// Enqueues a pipeline compilation job; marks pipeline failed if already shut down.
    void Submit(std::shared_ptr<LatePipeline> pipeline,
                std::function<LatePipeline::NativeHandle()> compile_fn) {
        if (!pipeline) {
            return;
        }
        if (!compile_fn) {
            pipeline->Fail();
            return;
        }
        {
            std::scoped_lock lk{queue_mutex_};
            if (stop_) {
                pipeline->Fail();
                return;
            }
            jobs_.emplace_back([p = std::move(pipeline), fn = std::move(compile_fn)]() mutable {
                try {
                    const LatePipeline::NativeHandle handle = fn();
                    p->Finish(handle, handle != 0);
                } catch (...) {
                    p->Fail();
                }
            });
        }
        queue_cv_.notify_one();
    }

    /// Enqueues a raw job onto the worker pool. Returns false if shutting down.
    bool SubmitRaw(std::function<void()> job) {
        if (!job) {
            return false;
        }
        {
            std::scoped_lock lk{queue_mutex_};
            if (stop_) {
                return false;
            }
            jobs_.push_back(std::move(job));
        }
        queue_cv_.notify_one();
        return true;
    }

    /// Registers a pending pipeline to be drained later by RegisterCompleted().
    void TrackPending(std::shared_ptr<LatePipeline> pipeline,
                      std::function<void(const LatePipeline&)> on_complete = {}) {
        if (!pipeline) {
            return;
        }
        std::scoped_lock lk{pending_mutex_};
        pending_.push_back(PendingEntry{std::move(pipeline), std::move(on_complete)});
        has_pending_.store(true, std::memory_order_release);
    }

    /// Drains all completed pending pipelines and invokes their completion callbacks.
    std::size_t RegisterCompleted() {
        std::vector<PendingEntry> completed;
        {
            std::scoped_lock lk{pending_mutex_};
            auto it = std::remove_if(pending_.begin(), pending_.end(), [&](PendingEntry& entry) {
                if (!entry.pipeline->Done()) {
                    return false;
                }
                completed.push_back(std::move(entry));
                return true;
            });
            pending_.erase(it, pending_.end());
            has_pending_.store(!pending_.empty(), std::memory_order_release);
        }
        for (const auto& entry : completed) {
            if (entry.on_complete) {
                entry.on_complete(*entry.pipeline);
            }
        }
        return completed.size();
    }

    [[nodiscard]] bool HasPending() const noexcept {
        return has_pending_.load(std::memory_order_acquire);
    }

    [[nodiscard]] std::size_t PendingCount() const {
        std::scoped_lock lk{pending_mutex_};
        return pending_.size();
    }

    [[nodiscard]] std::size_t WorkerCount() const noexcept {
        return config_.worker_count;
    }

    /// Drains all queued jobs and joins worker threads. Safe to call multiple times.
    void Shutdown() {
        {
            std::scoped_lock lk{queue_mutex_};
            if (stop_) {
                return;
            }
            stop_ = true;
        }
        queue_cv_.notify_all();
        JoinWorkers();
    }

private:
    struct PendingEntry {
        std::shared_ptr<LatePipeline> pipeline;
        std::function<void(const LatePipeline&)> on_complete;
    };

    void ApplyWorkerAffinity() const noexcept {
#ifdef __SWITCH__
        if (config_.enable_affinity && config_.core_mask != 0) {
            const std::int32_t ideal_core =
                (config_.core_mask & (config_.core_mask - 1)) != 0
                    ? -3
                    : static_cast<std::int32_t>(__builtin_ctzll(config_.core_mask));
            (void)svcSetThreadCoreMask(CUR_THREAD_HANDLE, ideal_core, config_.core_mask);
        }
        if (config_.low_priority) {
            (void)svcSetThreadPriority(CUR_THREAD_HANDLE, config_.thread_priority);
        }
#endif
    }

    void WorkerLoop() {
        ApplyWorkerAffinity();
        for (;;) {
            std::function<void()> job;
            {
                std::unique_lock lk{queue_mutex_};
                queue_cv_.wait(lk, [this] { return stop_ || !jobs_.empty(); });
                if (jobs_.empty()) {
                    return;
                }
                job = std::move(jobs_.front());
                jobs_.pop_front();
            }
            job();
        }
    }

    void StartWorkers() {
#ifdef __SWITCH__
        pthreads_.reserve(config_.worker_count);
        for (std::size_t i = 0; i < config_.worker_count; ++i) {
            pthread_attr_t attr{};
            pthread_attr_init(&attr);
            pthread_attr_setstacksize(&attr, config_.stack_size);
            pthread_t tid{};
            if (pthread_create(&tid, &attr, &LatePipelineCompiler::PthreadEntry, this) == 0) {
                pthreads_.push_back(tid);
            }
            pthread_attr_destroy(&attr);
        }
#else
        workers_.reserve(config_.worker_count);
        for (std::size_t i = 0; i < config_.worker_count; ++i) {
            workers_.emplace_back([this] { WorkerLoop(); });
        }
#endif
    }

    void JoinWorkers() {
#ifdef __SWITCH__
        for (pthread_t tid : pthreads_) {
            pthread_join(tid, nullptr);
        }
        pthreads_.clear();
#else
        for (auto& w : workers_) {
            if (w.joinable()) {
                w.join();
            }
        }
        workers_.clear();
#endif
    }

#ifdef __SWITCH__
    static void* PthreadEntry(void* arg) {
        static_cast<LatePipelineCompiler*>(arg)->WorkerLoop();
        return nullptr;
    }
    std::vector<pthread_t> pthreads_;
#else
    std::vector<std::thread> workers_;
#endif

    Config config_;
    std::mutex queue_mutex_;
    std::condition_variable queue_cv_;
    std::deque<std::function<void()>> jobs_;
    bool stop_ = false;

    mutable std::mutex pending_mutex_;
    std::vector<PendingEntry> pending_;
    std::atomic<bool> has_pending_{false};
};

} // namespace T8
