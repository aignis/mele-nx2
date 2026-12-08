#!/usr/bin/env python3
"""Host (ext4) + optional AArch64 single-TU verification for T4024 DirtyScanner Variante C."""
import argparse
import concurrent.futures
import os
import shutil
import subprocess
import sys
from pathlib import Path

SRC_ROOT = Path(__file__).resolve().parents[1]

TEST_CPP = r'''
#include <array>
#include <atomic>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <map>
#include <stdexcept>
#include <sys/mman.h>
#include <thread>
#include <vector>

#include "t8_dirty_scanner.h"

#undef assert
#define assert(expr)                                                                               \
    do {                                                                                           \
        if (!(expr)) {                                                                             \
            std::fprintf(stderr, "ASSERT FAIL line %d: %s\n", __LINE__, #expr);                    \
            std::abort();                                                                          \
        }                                                                                          \
    } while (false)

namespace Vulkan {
class Rasterizer {
public:
    void* env{};
};
} // namespace Vulkan

namespace {

struct MemMock {
    struct Range {
        VAddr begin;
        VAddr end;
    };
    std::vector<Range> mapped;
    uint64_t is_valid_calls{};
    std::vector<std::pair<VAddr, u64>> is_valid_args;

    bool check(VAddr a, u64 n) {
        ++is_valid_calls;
        is_valid_args.emplace_back(a, n);
        if (a < Core::MemoryManager::ManagedMinimum || n == 0 || n > UINT64_MAX - a) {
            return false;
        }
        for (const auto& r : mapped) {
            if (r.begin <= a && a + n <= r.end) {
                return true;
            }
        }
        return false;
    }

    void reset_counts() {
        is_valid_calls = 0;
        is_valid_args.clear();
    }
};

MemMock g_mem_mock;

} // namespace

bool Core::MemoryManager::IsValidMapping(VAddr a, u64 n) {
    return g_mem_mock.check(a, n ? n : 1);
}

namespace {

struct Harness {
    static constexpr VAddr Base = 0x50000000ULL;
    static constexpr u64 Bytes = 2ULL * 1024 * 1024; // 512 pages = 8 x 256 KiB blocks
    static constexpr u64 PageSize = VideoCore::DirtyScanner::PageSize;

    VideoCore::DirtyScanner scanner;
    Vulkan::Rasterizer raster;
    std::thread::id owner = std::this_thread::get_id();
    std::map<VAddr, unsigned> invalidated;
    VAddr gpu_alias_begin{};
    VAddr gpu_alias_end{};
    uint64_t gpu_image_check_calls{};
    std::vector<std::pair<VAddr, u64>> gpu_image_check_args;

    Harness() {
        void* p = ::mmap(reinterpret_cast<void*>(Base), Bytes, PROT_READ | PROT_WRITE,
                         MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE, -1, 0);
        assert(p == reinterpret_cast<void*>(Base));
        std::memset(p, 0x21, Bytes);
        g_mem_mock.mapped = {{Base, Base + Bytes}};
        g_mem_mock.reset_counts();
        raster.env = this;
        scanner.Bind(
            &raster,
            [](Vulkan::Rasterizer* r, VAddr a, u64 n) {
                auto& h = *static_cast<Harness*>(r->env);
                ++h.invalidated[a];
                h.scanner.NotifyWrite(a, n);
                return true;
            },
            [](Vulkan::Rasterizer*, VAddr, u64) { return false; }, this,
            [](const void* ctx) {
                return static_cast<const Harness*>(ctx)->owner == std::this_thread::get_id();
            },
            [](Vulkan::Rasterizer* r, VAddr a, u64 n) {
                auto& h = *static_cast<Harness*>(r->env);
                ++h.gpu_image_check_calls;
                h.gpu_image_check_args.emplace_back(a, n);
                if (h.gpu_alias_begin == h.gpu_alias_end) {
                    return false;
                }
                if (n > UINT64_MAX - a) {
                    return true;
                }
                return a < h.gpu_alias_end && h.gpu_alias_begin < a + n;
            });
        T8::Diag::options[T8_DIAG_HASH] = T8_HASH_TRACKED;
        ++T8::Diag::hash_revision;
    }

    ~Harness() {
        g_mem_mock.mapped.clear();
        ::munmap(reinterpret_cast<void*>(Base), Bytes);
    }

    VAddr page(unsigned idx) const { return Base + PageSize * idx; }

    void write_byte(unsigned idx, u8 val) {
        *reinterpret_cast<u8*>(page(idx)) = val;
        scanner.NotifyWrite(page(idx), 1);
    }

    void reset_call_counts() {
        g_mem_mock.reset_counts();
        gpu_image_check_calls = 0;
        gpu_image_check_args.clear();
    }
};

void test_staggered_32_frame_phases_and_renewal() {
    Harness h;
    constexpr unsigned Pages = 128; // two 256 KiB blocks with distinct phases
    h.scanner.Scan(h.page(0), Pages * Harness::PageSize);
    assert(h.scanner.GetTotalCounters().bytes_hashed == Pages * Harness::PageSize);
    assert(h.invalidated.size() == Pages);

    // The stagger is per 256 KiB block (word index), shared by its 64 pages.
    for (unsigned i = 0; i < 64; ++i) {
        const auto* e = h.scanner.InspectEntryForTest(h.page(i));
        assert(e != nullptr);
        assert(e->state == VideoCore::DirtyScanner::PageState::KNOWN);
        assert(e->next_verify_frame == 1);
    }
    for (unsigned i = 64; i < Pages; ++i) {
        const auto* e = h.scanner.InspectEntryForTest(h.page(i));
        assert(e != nullptr);
        assert(e->state == VideoCore::DirtyScanner::PageState::KNOWN);
        assert(e->next_verify_frame == 2);
    }

    // Frames 1..32: each block renews its 64 pages on its own phase frame; on the
    // other 31 frames the whole block is skipped in O(1). Same-frame repeats skip
    // both blocks in O(1).
    for (unsigned f = 1; f <= 32; ++f) {
        h.scanner.AdvanceFrame();
        const u64 hashed_before = h.scanner.GetTotalCounters().bytes_hashed;
        h.scanner.Scan(h.page(0), Pages * Harness::PageSize);
        const unsigned expected_pages = (f == 1 || f == 2) ? 64 : 0;
        assert(h.scanner.GetTotalCounters().bytes_hashed - hashed_before ==
               expected_pages * Harness::PageSize);
        // Same-frame repeat scan must skip both blocks in O(1).
        const u64 hashed_mid = h.scanner.GetTotalCounters().bytes_hashed;
        const u64 skips_mid = h.scanner.GetTotalCounters().gen_skips;
        h.scanner.Scan(h.page(0), Pages * Harness::PageSize);
        assert(h.scanner.GetTotalCounters().bytes_hashed == hashed_mid);
        assert(h.scanner.GetTotalCounters().gen_skips == skips_mid + Pages);
    }
    assert(h.scanner.InspectEntryForTest(h.page(0))->next_verify_frame ==
           1 + VideoCore::DirtyScanner::SafetyFrames);
    assert(h.scanner.InspectEntryForTest(h.page(64))->next_verify_frame ==
           2 + VideoCore::DirtyScanner::SafetyFrames);

    // Second 32-frame cycle (33..64): phases stay 33 and 34.
    for (unsigned f = 33; f <= 64; ++f) {
        h.scanner.AdvanceFrame();
        const u64 hashed_before = h.scanner.GetTotalCounters().bytes_hashed;
        h.scanner.Scan(h.page(0), Pages * Harness::PageSize);
        const unsigned expected_pages = (f == 33 || f == 34) ? 64 : 0;
        assert(h.scanner.GetTotalCounters().bytes_hashed - hashed_before ==
               expected_pages * Harness::PageSize);
    }
    std::printf("[t4024] PASS test_staggered_32_frame_phases_and_renewal\n");
}

void test_block_skip_256k_and_hoisted_invariants() {
    Harness h;
    constexpr unsigned Pages = 128; // 512 KiB = two 256 KiB blocks
    h.scanner.Scan(h.page(0), Pages * Harness::PageSize);

    // Same frame repeat: 1 IsValidMapping call, 1 gpu_image_modified call, 0 bytes hashed, 128 gen_skips.
    h.reset_call_counts();
    const u64 hashed0 = h.scanner.GetTotalCounters().bytes_hashed;
    const u64 skips0 = h.scanner.GetTotalCounters().gen_skips;
    const u64 visits0 = h.scanner.GetTotalCounters().pages_visited;
    h.scanner.Scan(h.page(0), Pages * Harness::PageSize);
    assert(g_mem_mock.is_valid_calls == 1);
    assert(g_mem_mock.is_valid_args[0] == std::make_pair(h.page(0), Pages * Harness::PageSize));
    assert(h.gpu_image_check_calls == 1);
    assert(h.gpu_image_check_args[0] == std::make_pair(h.page(0), Pages * Harness::PageSize));
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed0);
    assert(h.scanner.GetTotalCounters().gen_skips == skips0 + Pages);
    assert(h.scanner.GetTotalCounters().pages_visited == visits0 + Pages);

    // Sub-range mask inside a partially-known word: register pages 192..195 only (mask = 0xF).
    h.scanner.Scan(h.page(192), 4 * Harness::PageSize);
    h.reset_call_counts();
    const u64 skips1 = h.scanner.GetTotalCounters().gen_skips;
    const u64 hashed1 = h.scanner.GetTotalCounters().bytes_hashed;
    h.scanner.Scan(h.page(192), 4 * Harness::PageSize);
    assert(g_mem_mock.is_valid_calls == 1);
    assert(h.gpu_image_check_calls == 1);
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed1);
    assert(h.scanner.GetTotalCounters().gen_skips == skips1 + 4);

    // Adjacent un-registered page 196 must NOT be skipped even though word has known bits.
    h.scanner.Scan(h.page(192), 5 * Harness::PageSize);
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed1 + Harness::PageSize);

    // T8_HASH_FULL (tracked == false) must NEVER take the O(1) block skip.
    T8::Diag::options[T8_DIAG_HASH] = T8_HASH_FULL;
    h.scanner.AdvanceGen();
    const u64 hashed_full = h.scanner.GetTotalCounters().bytes_hashed;
    h.scanner.Scan(h.page(0), Pages * Harness::PageSize);
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed_full + Pages * Harness::PageSize);
    T8::Diag::options[T8_DIAG_HASH] = T8_HASH_TRACKED;

    std::printf("[t4024] PASS test_block_skip_256k_and_hoisted_invariants\n");
}

void test_notify_write_and_word_min_expiry() {
    Harness h;
    const u64 PageSize = Harness::PageSize;

    // Frame 0: pages 4 and 5 (word 0, phase 0) start NEVER -> due at frame 1.
    h.scanner.Scan(h.page(4), 2 * PageSize);
    assert(h.scanner.InspectEntryForTest(h.page(4))->next_verify_frame == 1);
    assert(h.scanner.InspectEntryForTest(h.page(5))->next_verify_frame == 1);

    // Frame 1: both expire together and renew to 1 + SafetyFrames (33).
    h.scanner.AdvanceFrame();
    const u64 hashed_f1 = h.scanner.GetTotalCounters().bytes_hashed;
    h.scanner.Scan(h.page(4), 2 * PageSize);
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed_f1 + 2 * PageSize);
    assert(h.scanner.InspectEntryForTest(h.page(4))->next_verify_frame ==
           1 + VideoCore::DirtyScanner::SafetyFrames);

    // Frame 2: register page 50 (same word) -> next 3; word_min drops from 33 to 3.
    h.scanner.AdvanceFrame();
    h.scanner.Scan(h.page(50), PageSize);
    assert(h.scanner.InspectEntryForTest(h.page(50))->next_verify_frame == 3);

    // Frame 3: page 50 is due while page 4 is not; the word skip must not fire with a
    // stale min, so page 4 is only skipped per entry (zero hashes).
    h.scanner.AdvanceFrame();
    const u64 hashed_f3 = h.scanner.GetTotalCounters().bytes_hashed;
    const u64 skips_f3 = h.scanner.GetTotalCounters().gen_skips;
    h.scanner.Scan(h.page(4), PageSize);
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed_f3);
    assert(h.scanner.GetTotalCounters().gen_skips == skips_f3 + 1);

    // Still frame 3: page 50 expires, renews to 35; word_min recomputes to 33 (page 4).
    const u64 hashed_f3b = h.scanner.GetTotalCounters().bytes_hashed;
    h.scanner.Scan(h.page(50), PageSize);
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed_f3b + PageSize);
    assert(h.scanner.InspectEntryForTest(h.page(50))->next_verify_frame ==
           3 + VideoCore::DirtyScanner::SafetyFrames);

    // Frame 4: word_min is 33, so the 2-page range skips in O(1) without hashes.
    h.scanner.AdvanceFrame();
    const u64 hashed_f4 = h.scanner.GetTotalCounters().bytes_hashed;
    const u64 skips_f4 = h.scanner.GetTotalCounters().gen_skips;
    h.scanner.Scan(h.page(4), 2 * PageSize);
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed_f4);
    assert(h.scanner.GetTotalCounters().gen_skips == skips_f4 + 2);

    // NotifyWrite on page 4 with changed content: only that page is rehashed and
    // renewed to 36; page 5 keeps its still-valid entry.
    const u64 inv_before = h.invalidated[h.page(4)];
    h.write_byte(4, 0x77);
    const u64 hashed_f4b = h.scanner.GetTotalCounters().bytes_hashed;
    h.scanner.Scan(h.page(4), 2 * PageSize);
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed_f4b + PageSize);
    assert(h.invalidated[h.page(4)] == inv_before + 1);
    assert(h.scanner.InspectEntryForTest(h.page(4))->next_verify_frame ==
           4 + VideoCore::DirtyScanner::SafetyFrames);

    // Frame 5: the range skips O(1) again.
    h.scanner.AdvanceFrame();
    const u64 hashed_f5 = h.scanner.GetTotalCounters().bytes_hashed;
    const u64 skips_f5 = h.scanner.GetTotalCounters().gen_skips;
    h.scanner.Scan(h.page(4), 2 * PageSize);
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed_f5);
    assert(h.scanner.GetTotalCounters().gen_skips == skips_f5 + 2);

    // Unmap page 4: known_bitmap clears bit 4 and page 5 remains the word min (36).
    h.scanner.OnUnmap(h.page(4), PageSize);
    assert(h.scanner.InspectEntryForTest(h.page(4))->state ==
           VideoCore::DirtyScanner::PageState::NEVER);
    h.scanner.AdvanceFrame();
    const u64 hashed_f6 = h.scanner.GetTotalCounters().bytes_hashed;
    const u64 skips_f6 = h.scanner.GetTotalCounters().gen_skips;
    h.scanner.Scan(h.page(5), PageSize);
    assert(h.scanner.GetTotalCounters().bytes_hashed == hashed_f6);
    assert(h.scanner.GetTotalCounters().gen_skips == skips_f6 + 1);

    std::printf("[t4024] PASS test_notify_write_and_word_min_expiry\n");
}

void test_fallback_gpu_alias_and_partial_mapping() {
    // 1) GPU alias fallback: page 5 of a 64-page block is GPU-modified.
    {
        Harness h;
        constexpr unsigned Pages = 64;
        h.gpu_alias_begin = h.page(5);
        h.gpu_alias_end = h.page(6);
        h.reset_call_counts();
        h.scanner.Scan(h.page(0), Pages * Harness::PageSize);
        // 1 range check + 64 per-page checks in fallback.
        assert(g_mem_mock.is_valid_calls == 1 + Pages);
        assert(h.gpu_image_check_calls == 1 + Pages);
        assert(h.invalidated.count(h.page(5)) == 0);
        const auto* e5 = h.scanner.InspectEntryForTest(h.page(5));
        assert(e5 == nullptr || e5->state == VideoCore::DirtyScanner::PageState::NEVER);
        assert(h.invalidated.size() == Pages - 1);
        assert(h.scanner.GetTotalCounters().bytes_hashed == (Pages - 1) * Harness::PageSize);

        // Next scan while GPU alias is still active: page 5 still skipped, 0..4 & 6..63 skipped per-entry.
        h.reset_call_counts();
        const u64 hashed1 = h.scanner.GetTotalCounters().bytes_hashed;
        h.scanner.Scan(h.page(0), Pages * Harness::PageSize);
        assert(h.gpu_image_check_calls == 1 + Pages);
        assert(h.scanner.GetTotalCounters().bytes_hashed == hashed1);

        // Release GPU ownership: page 5 becomes KNOWN (only 1 page hashed).
        h.gpu_alias_begin = 0;
        h.gpu_alias_end = 0;
        h.reset_call_counts();
        h.scanner.Scan(h.page(0), Pages * Harness::PageSize);
        assert(h.gpu_image_check_calls == 1); // fast path! (bit 5 not yet in known_bitmap)
        assert(h.invalidated[h.page(5)] == 1);
        assert(h.scanner.GetTotalCounters().bytes_hashed == hashed1 + Harness::PageSize);

        // Now all 64 bits are set in known_bitmap -> next Scan skips entire 256 KiB block in O(1)!
        h.reset_call_counts();
        const u64 hashed2 = h.scanner.GetTotalCounters().bytes_hashed;
        const u64 skips2 = h.scanner.GetTotalCounters().gen_skips;
        h.scanner.Scan(h.page(0), Pages * Harness::PageSize);
        assert(g_mem_mock.is_valid_calls == 1);
        assert(h.gpu_image_check_calls == 1);
        assert(h.scanner.GetTotalCounters().bytes_hashed == hashed2);
        assert(h.scanner.GetTotalCounters().gen_skips == skips2 + Pages);
    }

    // 2) Partial mapping fallback: pages 0..2 and 4..7 mapped, page 3 unmapped.
    {
        Harness h;
        g_mem_mock.mapped = {
            {h.page(0), h.page(3)},
            {h.page(4), h.page(8)},
        };
        h.reset_call_counts();
        h.scanner.Scan(h.page(0), 8 * Harness::PageSize);
        // 1 range check (false) + 8 per-page checks; gpu_image_check called only for 7 mapped pages.
        assert(g_mem_mock.is_valid_calls == 1 + 8);
        assert(h.gpu_image_check_calls == 7);
        assert(h.scanner.GetTotalCounters().t8_scan_unmapped == 1);
        assert(h.invalidated.size() == 7);
        assert(h.invalidated.count(h.page(3)) == 0);
        assert(h.scanner.GetTotalCounters().bytes_hashed == 7 * Harness::PageSize);
    }

    std::printf("[t4024] PASS test_fallback_gpu_alias_and_partial_mapping\n");
}

} // namespace

int main() {
    test_staggered_32_frame_phases_and_renewal();
    test_block_skip_256k_and_hoisted_invariants();
    test_notify_write_and_word_min_expiry();
    test_fallback_gpu_alias_and_partial_mapping();
    std::printf("ALL_T4024_DIRTY_SCANNER_TESTS_PASS\n");
    return 0;
}
'''


def sync_workspace_to_ext4(dst: Path):
    """Copy source dirs to /home ext4 so -I never crosses /mnt/v (decision #920)."""
    dst.mkdir(parents=True, exist_ok=True)
    rel_dirs = [
        'renderer/base133',
        'renderer/switch_videocore/tests',
        'renderer/switch_videocore/diagnostics',
        'runtime/switch/source',
        'third_party/noncorpus',
    ]
    for rel in rel_dirs:
        src_dir = SRC_ROOT / rel
        dst_dir = dst / rel
        dst_dir.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ['rsync', '-a', '--delete', str(src_dir) + '/', str(dst_dir) + '/'],
            check=True,
        )


def write_host_shims(shim: Path):
    (shim / 'common').mkdir(parents=True, exist_ok=True)
    (shim / 'core').mkdir(parents=True, exist_ok=True)
    (shim / 'common' / 'assert.h').write_text('''#pragma once
#include <cstdio>
#include <cstdlib>
#define ASSERT(_a_) do { if (!(_a_)) { std::fprintf(stderr, "ASSERT fail\\n"); std::abort(); } } while (false)
#define ASSERT_MSG(_a_, ...) do { if (!(_a_)) { std::fprintf(stderr, "ASSERT fail\\n"); std::abort(); } } while (false)
#define DEBUG_ASSERT(_a_) ((void)0)
#define DEBUG_ASSERT_MSG(_a_, ...) ((void)0)
#define UNREACHABLE() std::abort()
#define UNREACHABLE_MSG(...) std::abort()
''')
    (shim / 'core' / 'memory.h').write_text('''#pragma once
#include "common/types.h"
#include <cstdint>
namespace Core {
class MemoryManager {
public:
    static constexpr VAddr ManagedMinimum = 0x400000;
    static MemoryManager* Instance() { static MemoryManager m; return &m; }
    bool IsValidMapping(VAddr addr, u64 size = 0);
};
using Memory = MemoryManager;
} // namespace Core
''')


def run_host_tests(ws: Path):
    bld = ws / 'build_host'
    shim = bld / 'shim'
    bld.mkdir(parents=True, exist_ok=True)
    write_host_shims(shim)

    flags = [
        '-std=gnu++23', '-O2', '-DNDEBUG',
        '-DT8_DIRTY_SCANNER_TEST=1',
        '-DBOOST_ALL_NO_LIB',
        '-DBOOST_PLATFORM_CONFIG="boost/config/user.hpp"',
        '-I' + str(shim),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '01'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '00'),
        '-I' + str(ws / 'renderer' / 'base133' / 'layers' / '07'),
        '-I' + str(ws / 'renderer' / 'base133' / 'base'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'xxhash'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'align' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'range' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'optional' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'utility' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'tuple' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost' / 'libs' / 'iterator' / 'include'),
        '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'ext-boost'),
        '-I' + str(ws / 'runtime' / 'switch' / 'source'),
    ]

    xxh_c = bld / 'xxhash_impl.c'
    xxh_c.write_text('#define XXH_STATIC_LINKING_ONLY\n#define XXH_IMPLEMENTATION\n#include "xxhash.h"\n')
    xxh_o = bld / 'xxhash_impl.o'
    subprocess.run(
        ['gcc', '-O2', '-c', '-I' + str(ws / 'third_party' / 'noncorpus' / 'headers' / 'xxhash'),
         str(xxh_c), '-o', str(xxh_o)],
        check=True,
    )

    # 1. Existing T2093 standalone DirtyScanner regressions + benchmark
    t2093_src = bld / 't2093_shim.cpp'
    t2093_src.write_text('''
#include "core/memory.h"
bool Core::MemoryManager::IsValidMapping(VAddr addr, u64 size) {
    const u64 sz = size ? size : 1;
    return addr >= 0x50000000ULL && sz <= 16ULL * 1024 * 1024 &&
           addr + sz <= 0x50000000ULL + 16ULL * 1024 * 1024;
}
''')
    t2093_bin = bld / 't2093_dirty_scanner'
    subprocess.run(
        ['g++', *flags, '-include', str(t2093_src),
         '-DT2093_SCANNER_ONLY', '-DT2093_HEADER="t8_dirty_scanner.h"',
         '-x', 'c++', str(ws / 'renderer' / 'switch_videocore' / 'tests' / 'dirty_scanner_ranges.inc'),
         '-x', 'none', str(xxh_o), '-o', str(t2093_bin), '-lpthread'],
        check=True,
    )
    res_t2093 = subprocess.run([str(t2093_bin)], text=True, capture_output=True, check=True)
    for line in res_t2093.stdout.splitlines():
        print(line, flush=True)
    assert 'REGRESSIONS_PASS' in res_t2093.stdout

    # 2. T4024 comprehensive unit tests
    test_src = bld / 'test_t4024.cpp'
    test_src.write_text(TEST_CPP)
    test_bin = bld / 'test_t4024'
    subprocess.run(
        ['g++', *flags, '-Wall', '-Wextra', '-Wno-unused-parameter',
         '-Wno-missing-field-initializers', '-Wno-misleading-indentation', '-Werror',
         str(test_src), str(xxh_o), '-o', str(test_bin), '-lpthread'],
        check=True,
    )
    res_t4024 = subprocess.run([str(test_bin)], text=True, capture_output=True)
    for line in res_t4024.stdout.splitlines():
        print(line, flush=True)
    if res_t4024.stderr:
        sys.stderr.write(res_t4024.stderr)
    if res_t4024.returncode != 0:
        raise RuntimeError(f'test_t4024 exited with code {res_t4024.returncode}')
    assert 'ALL_T4024_DIRTY_SCANNER_TESTS_PASS' in res_t4024.stdout


def run_aarch64_checks(ws: Path):
    tc = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
    libounce = Path('/opt/devkitpro/libounce/include')
    if not Path(tc + 'g++').exists() or not libounce.exists():
        raise RuntimeError('devkitA64 or libounce not found')
    S = str(ws)
    bld = ws / 'build_a64'
    bld.mkdir(parents=True, exist_ok=True)
    flags = [
        '-std=gnu++23', '-O2', '-DNDEBUG', '-D__SWITCH__', '-D__SWITCH2__',
        '-DFMT_HEADER_ONLY', '-DSPDLOG_HEADER_ONLY', '-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0',
        '-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0',
        '-DT577_ENABLE=1', '-DT3367_BLACKBOX_GUARD=1', '-DR0V3_SOURCE_COMMIT="t4024test"',
        '-DLIFT_T73_SIX_CORE', '-DLIFT_SYNC_CHECKS',
        '-DT292_BUFFER_GC=1', '-DT292_BUDGET_MIB=0', '-DME1_HOST_IMPORT_BUFFERS=1', '-DXBYAK_DONT_USE_MMAP',
        '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE', '-mno-outline-atomics', '-Wno-attributes',
        '-I' + S + '/renderer/base133/layers/01', '-I' + S + '/renderer/base133/layers/02',
        '-I' + S + '/renderer/base133/layers/03', '-I' + S + '/renderer/base133/layers/04',
        '-I' + S + '/renderer/base133/layers/05', '-I' + S + '/renderer/base133/layers/06',
        '-I' + S + '/renderer/base133/layers/08', '-I' + S + '/renderer/base133/layers/09',
        '-I' + S + '/renderer/base133/layers/10',
        '-I' + S + '/renderer/base133/base',
        '-I' + S + '/renderer/base133/fallback-f952',
        '-I' + S + '/third_party/noncorpus/headers/vulkan-headers/include',
        '-I' + S + '/third_party/noncorpus/spdlog/include',
        '-I' + S + '/third_party/noncorpus/fmt/include',
        '-I' + S + '/third_party/noncorpus/headers/magic_enum/include',
        '-I' + S + '/third_party/noncorpus/headers/robin-map/include',
        '-I' + S + '/third_party/noncorpus/headers/tracy/public',
        '-I' + S + '/third_party/noncorpus/headers/half/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/align/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/range/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/optional/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/utility/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/tuple/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost/libs/iterator/include',
        '-I' + S + '/third_party/noncorpus/headers/ext-boost',
        '-I' + S + '/third_party/noncorpus/headers/vma/include',
        '-I' + S + '/third_party/noncorpus/sirit/include',
        '-I' + S + '/third_party/noncorpus/sirit/externals/SPIRV-Headers/include',
        '-I' + S + '/third_party/noncorpus/headers/xxhash',
        '-I' + S + '/third_party/noncorpus/glslang/glslang/..',
        '-I' + S + '/third_party/noncorpus/generated/include',
        '-I' + S + '/third_party/noncorpus/generated/glslang-build',
        '-I' + S + '/third_party/noncorpus/miniz',
        '-I/opt/devkitpro/libounce/include',
        '-I/opt/devkitpro/libnx/include',
        '-I/opt/devkitpro/portlibs/switch2/include',
        '-I' + S + '/runtime/switch/source',
        '-I' + S + '/renderer/switch_videocore/diagnostics',
        '-I' + S + '/renderer/base133/layers/00',
        '-I' + S + '/renderer/base133/layers/07',
        '-include', S + '/renderer/base133/layers/02/t8_guest_memory.h',
    ]
    tus = [
        ('a64_buffer_cache.o', S + '/renderer/base133/layers/01/buffer_cache.cpp'),
        ('a64_texture_cache.o', S + '/renderer/base133/layers/01/texture_cache.cpp'),
        ('a64_vk_rasterizer.o', S + '/renderer/base133/layers/01/vk_rasterizer.cpp'),
        ('a64_backend.o', S + '/renderer/base133/layers/01/backend.cpp'),
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        def compile_one(item):
            oname, src_f = item
            subprocess.run([tc + 'g++', *flags, '-c', src_f, '-o', str(bld / oname)], check=True)
            return oname
        for oname in ex.map(compile_one, tus):
            print(f'[aarch64-tu] PASS {oname}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--aarch64-check', action='store_true',
                    help='Also compile base133 Switch TUs that include t8_dirty_scanner.h (-c only, no NRO)')
    ap.add_argument('--keep-ws', action='store_true')
    args = ap.parse_args()
    ws = Path.home() / 't4024_ws'
    try:
        sync_workspace_to_ext4(ws)
        run_host_tests(ws)
        if args.aarch64_check:
            run_aarch64_checks(ws)
    finally:
        if not args.keep_ws and ws.exists():
            shutil.rmtree(ws, ignore_errors=True)


if __name__ == '__main__':
    main()
