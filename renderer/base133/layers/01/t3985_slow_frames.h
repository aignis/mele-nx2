// SPDX-License-Identifier: MIT
#pragma once
#include <atomic>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <mutex>

extern "C" int lift_capture_io_close_untracked(FILE* f) __attribute__((weak));

namespace T3985 {

struct SlowFrameSample {
    uint64_t frame{};
    uint64_t total_ns{};
    uint64_t main_cpu_ns{};
    uint64_t main_wall_ns{};
    uint64_t cp_wall_ns{};
    uint64_t cp_cpu_ns{};
    uint64_t scan_ns{};
    uint64_t gpu_ns{};
    uint64_t gpu_submits{};
    uint64_t present_ns{};
    uint64_t ticket_wait_ns{};
};

class SlowFrames {
public:
    static constexpr uint64_t kThresholdNs = 50000000ull; // 50 ms
    static constexpr size_t kBufferCap = 4096;

    static SlowFrames& Instance() {
        static SlowFrames inst;
        return inst;
    }

    void SetLastPresent(uint64_t present_ns, uint64_t ticket_wait_ns) {
        last_present_ns_.store(present_ns, std::memory_order_relaxed);
        last_ticket_wait_ns_.store(ticket_wait_ns, std::memory_order_relaxed);
    }

    void ReadLastPresent(uint64_t& present_ns, uint64_t& ticket_wait_ns) const {
        present_ns = last_present_ns_.load(std::memory_order_relaxed);
        ticket_wait_ns = last_ticket_wait_ns_.load(std::memory_order_relaxed);
    }

    bool Start(const char* path) {
        std::lock_guard<std::mutex> lock(mutex_);
        CloseLocked();
        if (!path || !path[0]) return false;
        std::snprintf(path_, sizeof(path_), "%s", path);
        file_ = std::fopen(path_, "wb");
        used_ = 0;
        return file_ != nullptr;
    }

    bool StartFromPresentPath(const char* present_path) {
        if (!present_path || !present_path[0]) return false;
        char derived[512]{};
        const char* slash = std::strrchr(present_path, '/');
        const char* bslash = std::strrchr(present_path, '\\');
        const char* sep = (bslash && (!slash || bslash > slash)) ? bslash : slash;
        if (sep) {
            size_t dir_len = static_cast<size_t>(sep - present_path + 1);
            if (dir_len + sizeof("slow-frames.jsonl") > sizeof(derived)) return false;
            std::memcpy(derived, present_path, dir_len);
            std::snprintf(derived + dir_len, sizeof(derived) - dir_len, "slow-frames.jsonl");
        } else {
            std::snprintf(derived, sizeof(derived), "slow-frames.jsonl");
        }
        return Start(derived);
    }

    bool Record(const SlowFrameSample& s) {
        if (s.total_ns <= kThresholdNs) return false;
        std::lock_guard<std::mutex> lock(mutex_);
        if (!file_) return false;
        char line[512];
        int n = std::snprintf(
            line, sizeof(line),
            "{\"frame\":%llu,\"total_ms\":%.2f,\"total_ns\":%llu,"
            "\"main_cpu_ns\":%llu,\"main_wall_ns\":%llu,"
            "\"cp_wall_ns\":%llu,\"cp_cpu_ns\":%llu,\"scan_ns\":%llu,"
            "\"gpu_ns\":%llu,\"gpu_submits\":%llu,"
            "\"present_ns\":%llu,\"ticket_wait_ns\":%llu}\n",
            static_cast<unsigned long long>(s.frame),
            static_cast<double>(s.total_ns) / 1e6,
            static_cast<unsigned long long>(s.total_ns),
            static_cast<unsigned long long>(s.main_cpu_ns),
            static_cast<unsigned long long>(s.main_wall_ns),
            static_cast<unsigned long long>(s.cp_wall_ns),
            static_cast<unsigned long long>(s.cp_cpu_ns),
            static_cast<unsigned long long>(s.scan_ns),
            static_cast<unsigned long long>(s.gpu_ns),
            static_cast<unsigned long long>(s.gpu_submits),
            static_cast<unsigned long long>(s.present_ns),
            static_cast<unsigned long long>(s.ticket_wait_ns));
        if (n <= 0) return false;
        size_t len = static_cast<size_t>(n);
        if (len >= sizeof(line)) len = sizeof(line) - 1;
        if (used_ + len > kBufferCap) {
            FlushLocked();
        }
        if (len > kBufferCap) {
            std::fwrite(line, 1, len, file_);
            std::fflush(file_);
        } else {
            std::memcpy(buf_ + used_, line, len);
            used_ += len;
        }
        return true;
    }

    void Flush() {
        std::lock_guard<std::mutex> lock(mutex_);
        FlushLocked();
    }

    void Stop() {
        std::lock_guard<std::mutex> lock(mutex_);
        CloseLocked();
    }

private:
    SlowFrames() = default;
    ~SlowFrames() { Stop(); }

    void FlushLocked() {
        if (file_ && used_ > 0) {
            std::fwrite(buf_, 1, used_, file_);
            std::fflush(file_);
            used_ = 0;
        }
    }

    void CloseLocked() {
        if (!file_) return;
        FlushLocked();
        if (lift_capture_io_close_untracked) {
            lift_capture_io_close_untracked(file_);
        } else {
            std::fflush(file_);
            std::fclose(file_);
        }
        file_ = nullptr;
    }

    std::mutex mutex_;
    FILE* file_{};
    char path_[512]{};
    char buf_[kBufferCap]{};
    size_t used_{};
    std::atomic<uint64_t> last_present_ns_{};
    std::atomic<uint64_t> last_ticket_wait_ns_{};
};

} // namespace T3985
