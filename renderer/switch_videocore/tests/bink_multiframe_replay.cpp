// SPDX-License-Identifier: GPL-3.0-or-later
// Real multi-frame Bink Normandy replay over the real overlay + DirtyScanner
// WITHOUT calling lift_vc_invalidate_memory between frames (Switch 2 CPU write model).
#include <algorithm>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <stdexcept>
#include <string>
#include <vector>
#include <unistd.h>

#include "common/elf_info.h"
#include "common/logging/log.h"
#include "core/libraries/kernel/time.h"
#include "core/libraries/videoout/video_out.h"
#include "core/loader/symbols_resolver.h"
#include "core/memory.h"
#include "input/controller.h"
#include "lift_videocore_abi.h"
#include "renderer/replay/pm4_alloc_probe.h"
#include "sdl_window.h"
namespace Me1 {
#include "renderer/replay/capture.h"
}

extern Frontend::WindowSDL* g_window;

static void check(bool ok, const char* msg) {
    if (!ok) {
        throw std::runtime_error(msg);
    }
}

static void trace(const char* op, int rc) {
    std::fprintf(stderr, "T8B_BINK_ABI %s result=%d\n", op, rc);
    std::fflush(nullptr);
    check(rc == 0, op);
}

int main(int argc, char** argv) {
    std::setvbuf(stdout, nullptr, _IONBF, 0);
    std::setvbuf(stderr, nullptr, _IONBF, 0);
    try {
        // Usage: bink-multiframe-replay <cap1> <target1> [<cap2> <target2> ...]
        check(argc >= 3 && ((argc - 1) % 2 == 0),
              "usage: bink-multiframe-replay <cap1.me1cap> <target1_hex> [...]");
        const int nframes = (argc - 1) / 2;
        std::vector<std::string> cap_paths;
        std::vector<uint64_t> targets;
        for (int i = 0; i < nframes; ++i) {
            cap_paths.emplace_back(argv[1 + i * 2]);
            targets.push_back(std::stoull(argv[2 + i * 2], nullptr, 0));
        }

        Common::PSFAttributes attributes{};
        attributes.raw = 545259552;
        Common::ElfInfo::Instance().InitializeForReplay(0x08008011, 0x08008000, attributes,
                                                        "CUSA19500", "Mass Effect", "01.00");
        Common::Log::Setup("t8b-bink");
        Core::Loader::SymbolsResolver symbols;
        Libraries::Kernel::RegisterTime(&symbols);
        auto* controls = new Input::GameControllers;
        auto* window = new Frontend::WindowSDL(1920, 1080, controls, "T8b Bink multi-frame");
        g_window = window;

        auto* memory = Core::Memory::Instance();
        trace("init", lift_vc_init(window, 1920, 1080, nullptr, 0x100000000ULL));

        // Collect union of all guest ranges across all frames so we map once.
        struct Region {
            u64 lo, hi;
        };
        std::vector<Region> regions, merged;
        constexpr u64 minimum = 0x400000, page = 0x10000;
        for (int f = 0; f < nframes; ++f) {
            Me1::Capture cap(cap_paths[f]);
            for (auto r : cap.ranges) {
                if (r.guest + r.size > minimum) {
                    regions.push_back({std::max(minimum, r.guest & ~(page - 1)),
                                       (r.guest + r.size + page - 1) & ~(page - 1)});
                }
            }
        }
        std::sort(regions.begin(), regions.end(), [](auto a, auto b) { return a.lo < b.lo; });
        for (auto r : regions) {
            if (!merged.empty() && r.lo <= merged.back().hi) {
                merged.back().hi = std::max(merged.back().hi, r.hi);
            } else {
                merged.push_back(r);
            }
        }
        for (auto r : merged) {
            auto n = r.hi - r.lo;
            auto physical = memory->Allocate(0, memory->GetTotalDirectSize(), n, page, 0);
            check(physical != PAddr(-1), "physical allocation");
            void* actual = nullptr;
            auto rc = memory->MapMemory(
                &actual, r.lo, n, Core::MemoryProt::CpuReadWrite | Core::MemoryProt::GpuReadWrite,
                Core::MemoryMapFlags::Fixed | Core::MemoryMapFlags::NoOverwrite,
                Core::VMAType::Direct, "T8b bink capture", false, physical, page);
            check(rc == 0 && reinterpret_cast<u64>(actual) == r.lo, "identity guest mapping");
        }

        // Register all unique targets (typically 0x55c20000 and 0x56420000).
        std::vector<uint64_t> unique_targets;
        for (auto t : targets) {
            if (std::find(unique_targets.begin(), unique_targets.end(), t) == unique_targets.end()) {
                unique_targets.push_back(t);
            }
        }
        LiftVcBufferAttr attr{};
        attr.pixel_format = u32(Libraries::VideoOut::PixelFormat::A8R8G8B8Srgb);
        attr.tiling_mode = u32(Libraries::VideoOut::TilingMode::Tile);
        attr.width = 1920;
        attr.height = 1080;
        attr.pitch = 1920;
        trace("register_buffers",
              lift_vc_register_buffers(0, u32(unique_targets.size()), unique_targets.data(), &attr));

        for (int f = 0; f < nframes; ++f) {
            Me1::Capture cap(cap_paths[f]);
            // Write guest memory directly on CPU WITHOUT calling lift_vc_invalidate_memory!
            // On frame 0 this loads initial memory; on frames 1..N-1 this simulates CPU writes
            // (new Bink coefficients, frame state, DCB) between flips on Switch 2.
            u64 pages_changed = 0;
            for (auto r : cap.ranges) {
                for (u64 a = std::max(minimum, r.guest); a < r.guest + r.size;) {
                    auto n = std::min<u64>(8 << 20, r.guest + r.size - a);
                    auto data = cap.read(a, n);
                    auto* dst = reinterpret_cast<u8*>(a);
                    if (f == 0) {
                        std::memcpy(dst, data.data(), n);
                    } else {
                        for (u64 off = 0; off < n; off += 4096) {
                            const u64 chunk = std::min<u64>(4096, n - off);
                            if (std::memcmp(dst + off, data.data() + off, chunk) != 0) {
                                std::memcpy(dst + off, data.data() + off, chunk);
                                ++pages_changed;
                            }
                        }
                    }
                    a += n;
                }
            }
            std::fprintf(stderr, "T8B_BINK_FRAME idx=%d file=%s target=0x%llx changed_4k_pages=%llu\n",
                         f, cap_paths[f].c_str(), (unsigned long long)targets[f],
                         (unsigned long long)pages_changed);
            for (auto sub : cap.submits) {
                auto dcb = cap.dwords(sub.dcb, sub.dcb_bytes);
                auto ccb = sub.ccb_bytes ? cap.dwords(sub.ccb, sub.ccb_bytes) : std::vector<u32>{};
                LiftVcSpan d{sub.dcb, dcb.data(), u32(dcb.size())};
                LiftVcSpan c = ccb.empty() ? LiftVcSpan{0, nullptr, 0}
                                           : LiftVcSpan{sub.ccb, ccb.data(), u32(ccb.size())};
                trace("submit_gfx", lift_vc_submit_gfx(&d, 1, &c, 1));
            }
            const u32 buf_idx = u32(std::find(unique_targets.begin(), unique_targets.end(),
                                              targets[f]) -
                                    unique_targets.begin());
            trace("present", lift_vc_present(buf_idx, u64(f + 1)));
        }

        lift_vc_shutdown();
        std::fprintf(stderr, "T8B_BINK_DONE frames=%d\n", nframes);
        Common::Log::Flush();
        std::fflush(nullptr);
        ::_exit(0);
    } catch (const std::exception& e) {
        std::fprintf(stderr, "T8B_BINK_FAIL %s\n", e.what());
        std::fflush(nullptr);
        ::_exit(1);
    }
}
