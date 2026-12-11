// SPDX-License-Identifier: MIT
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <vector>

#include "t8_hud_measurements.h"
#include "t8_frame_profile.h"

namespace {
uint64_t g_mock_now_ns = 10000000000ull;
uint64_t g_mock_guest_ns = 16500000ull;
uint64_t g_mock_guest_ts = 9900000000ull;
uint64_t g_mock_cp_ns = 12250000ull;
uint64_t g_mock_cp_ts = 9950000000ull;
int g_mock_cp_rc = 1;
}

extern "C" uint64_t t8_profile_now_ns(void) {
    return g_mock_now_ns;
}

extern "C" uint64_t lift_overlay_guest_elapsed_ns(uint64_t* ts_ns_out) {
    if (ts_ns_out) *ts_ns_out = g_mock_guest_ts;
    return g_mock_guest_ns;
}

extern "C" int t8_cp_elapsed_snapshot(uint64_t* ns_out, uint64_t* ts_ns_out) {
    if (ns_out) *ns_out = g_mock_cp_ns;
    if (ts_ns_out) *ts_ns_out = g_mock_cp_ts;
    return g_mock_cp_rc;
}

extern "C" int t8_hud_measurements_snapshot(T8HudMeasurements* out) {
    if (!out || out->size != sizeof(T8HudMeasurements) || out->version != 1) return 0;
    out->frames = 1;
    out->guest_cpu_ns = 11000000ull;
    out->cp_cpu_ns = 9000000ull;
    out->gpu_elapsed_ns = 8400000ull;
    out->gpu_submits = 6;
    out->valid = T8HudGuestCpu | T8HudCpCpu | T8HudGpuElapsed;
    out->sample_age_ms = 12;
    return 1;
}

static void TestOverlayReadAndFormat() {
    T8HudMeasurements s = T8::HudMeasurements::Read();
    assert((s.valid & T8HudGuestElapsed) != 0);
    assert((s.valid & T8HudCpElapsed) != 0);
    assert(s.guest_elapsed_ns == 16500000ull);
    assert(s.cp_elapsed_ns == 12250000ull);

    char buf[1024]{};
    T8::HudMeasurements::Format(buf, sizeof(buf), s, 1280, 720);
    std::string out(buf);
    assert(out.find("GUEST transcurrida 16.50 ms ultimo frame") != std::string::npos);
    assert(out.find("CP transcurrida 12.25 ms ultimo frame") != std::string::npos);
    assert(out.find("GPU transcurrida 8.40 ms/frame (6 submits)") != std::string::npos);

    // Verify stale (>3s) timestamps fall back to "sin medida"
    g_mock_guest_ts = 5000000000ull;
    g_mock_cp_ts = 5000000000ull;
    T8HudMeasurements stale = T8::HudMeasurements::Read();
    assert((stale.valid & T8HudGuestElapsed) == 0);
    assert((stale.valid & T8HudCpElapsed) == 0);
    T8::HudMeasurements::Format(buf, sizeof(buf), stale, 1280, 720);
    std::string stale_out(buf);
    assert(stale_out.find("GUEST transcurrida sin medida ms ultimo frame") != std::string::npos);
    assert(stale_out.find("CP transcurrida sin medida ms ultimo frame") != std::string::npos);
}

static void TestSlowFramesDump() {
    namespace fs = std::filesystem;
    fs::path dir = fs::temp_directory_path() / "t3985_slow_frames_test";
    fs::remove_all(dir);
    fs::create_directories(dir);
    fs::path present_path = dir / "present-waits.jsonl";
    fs::path slow_path = dir / "slow-frames.jsonl";

    T8::Profile::snapshots.Reset();
    T8::Profile::cp_wall_ns.store(0, std::memory_order_relaxed);
    T8::Profile::gpu_ns.store(0, std::memory_order_relaxed);
    T8::Profile::gpu_ts_submits.store(0, std::memory_order_relaxed);
    T3985::Causes::Instance().Reset();
    T8::Profile::snapshots.Reset();

    assert(T3985::SlowFrames::Instance().StartFromPresentPath(present_path.string().c_str()));

    // Frame 1: 49 ms (<= 50 ms -> must NOT be recorded; its cause deltas must not leak into frame 3)
    T8::Profile::cp_wall_ns.fetch_add(10000000ull, std::memory_order_relaxed);
    T8::Profile::gpu_ns.fetch_add(5000000ull, std::memory_order_relaxed);
    T8::Profile::gpu_ts_submits.fetch_add(2, std::memory_order_relaxed);
    T3985::Causes::Instance().pipe_compile.Add(9000000ull);
    T3985::Causes::Instance().img_refresh.Add(2000000ull);
    T3985::SlowFrames::Instance().SetLastPresent(4000000ull, 1000000ull);
    LiftVcProfile f1{};
    f1.frames = 1;
    f1.F_ns = 49000000ull;
    f1.R_cp_ns = 8000000ull;
    f1.S_scan_ns = 2000000ull;
    assert(T8::Profile::snapshots.PublishOutcome(f1, 1, 1, 1, 1, 1, false, true, 1));

    // Frame 2: exactly 50 ms (<= 50 ms -> must NOT be recorded)
    LiftVcProfile f2{};
    f2.frames = 1;
    f2.F_ns = 50000000ull;
    assert(T8::Profile::snapshots.PublishOutcome(f2, 1, 2, 1, 1, 2, false, true, 2));

    // Frame 3: 62.5 ms (> 50 ms -> MUST be recorded with per-frame cause deltas only)
    T8::Profile::cp_wall_ns.fetch_add(21000000ull, std::memory_order_relaxed);
    T8::Profile::gpu_ns.fetch_add(14500000ull, std::memory_order_relaxed);
    T8::Profile::gpu_ts_submits.fetch_add(7, std::memory_order_relaxed);
    {
        T3985::CauseScope s_pipe{T3985::Causes::Instance().pipe_compile};
        g_mock_now_ns += 12000000ull;
    }
    {
        T3985::CauseScope s_shader{T3985::Causes::Instance().shader_compile};
        g_mock_now_ns += 4500000ull;
    }
    {
        T3985::CauseScope s_create{T3985::Causes::Instance().img_create};
        g_mock_now_ns += 3000000ull;
    }
    {
        T3985::CauseScope s_refresh{T3985::Causes::Instance().img_refresh};
        g_mock_now_ns += 1500000ull;
    }
    {
        T3985::CauseScope s_finish{T3985::Causes::Instance().finish};
        g_mock_now_ns += 7000000ull;
    }
    {
        T3985::CauseScope s_dl{T3985::Causes::Instance().img_download};
        g_mock_now_ns += 500000ull;
    }
    T3985::Causes::Instance().vkpc_save.Add(8000000ull);
    T3985::SlowFrames::Instance().SetLastPresent(18000000ull, 9500000ull);
    LiftVcProfile f3{};
    f3.frames = 1;
    f3.F_ns = 62500000ull;
    f3.R_cp_ns = 19000000ull;
    f3.S_scan_ns = 3500000ull;
    assert(T8::Profile::snapshots.PublishOutcome(f3, 1, 3, 1, 1, 3, false, true, 3));

    // Frame 4: 80 ms (> 50 ms -> MUST be recorded with zero causes when none occurred)
    T8::Profile::cp_wall_ns.fetch_add(30000000ull, std::memory_order_relaxed);
    T8::Profile::gpu_ns.fetch_add(22000000ull, std::memory_order_relaxed);
    T8::Profile::gpu_ts_submits.fetch_add(9, std::memory_order_relaxed);
    T3985::SlowFrames::Instance().SetLastPresent(25000000ull, 12000000ull);
    LiftVcProfile f4{};
    f4.frames = 1;
    f4.F_ns = 80000000ull;
    f4.R_cp_ns = 26000000ull;
    f4.S_scan_ns = 4100000ull;
    assert(T8::Profile::snapshots.PublishOutcome(f4, 1, 4, 1, 1, 4, false, true, 4));

    T3985::SlowFrames::Instance().Stop();

    std::ifstream ifs(slow_path);
    assert(ifs.is_open());
    std::vector<std::string> lines;
    std::string line;
    while (std::getline(ifs, line)) {
        if (!line.empty()) lines.push_back(line);
    }
    assert(lines.size() == 2);
    assert(lines[0].find("\"frame\":3") != std::string::npos);
    assert(lines[0].find("\"total_ns\":62500000") != std::string::npos);
    assert(lines[0].find("\"cp_wall_ns\":21000000") != std::string::npos);
    assert(lines[0].find("\"scan_ns\":3500000") != std::string::npos);
    assert(lines[0].find("\"gpu_ns\":14500000") != std::string::npos);
    assert(lines[0].find("\"gpu_submits\":7") != std::string::npos);
    assert(lines[0].find("\"present_ns\":18000000") != std::string::npos);
    assert(lines[0].find("\"ticket_wait_ns\":9500000") != std::string::npos);
    assert(lines[0].find("\"pipe_compiles\":1,\"pipe_compile_ns\":12000000") != std::string::npos);
    assert(lines[0].find("\"shader_compiles\":1,\"shader_compile_ns\":4500000") != std::string::npos);
    assert(lines[0].find("\"img_creates\":1,\"img_create_ns\":3000000") != std::string::npos);
    assert(lines[0].find("\"img_refreshes\":1,\"img_refresh_ns\":1500000") != std::string::npos);
    assert(lines[0].find("\"finishes\":1,\"finish_ns\":7000000") != std::string::npos);
    assert(lines[0].find("\"img_downloads\":1,\"img_download_ns\":500000") != std::string::npos);
    assert(lines[0].find("\"vkpc_saves\":1,\"vkpc_save_ns\":8000000") != std::string::npos);
    assert(lines[1].find("\"frame\":4") != std::string::npos);
    assert(lines[1].find("\"total_ns\":80000000") != std::string::npos);
    assert(lines[1].find("\"pipe_compiles\":0,\"pipe_compile_ns\":0") != std::string::npos);
    assert(lines[1].find("\"vkpc_saves\":0,\"vkpc_save_ns\":0") != std::string::npos);

    fs::remove_all(dir);
}

int main() {
    TestOverlayReadAndFormat();
    TestSlowFramesDump();
    std::printf("T3985 overlay + slow-frames unit test PASSED\n");
    return 0;
}
