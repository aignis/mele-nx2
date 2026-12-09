#!/usr/bin/env python3
"""Host and AArch64 verification suite for T3916 Control (T8::CpProf Reset at tramo=1)."""
import argparse
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE_INC = ROOT / 'renderer' / 'base133' / 'base'

CP_PROF_TEST_CPP = r'''
#define T8_CP_PROF_DEFINE_STATE
#include "t8_cp_scope_prof.h"

#include <atomic>
#include <cassert>
#include <cstdio>
#include <cstdlib>
#include <new>
#include <thread>

static std::atomic<uint64_t> g_alloc_calls{0};
static std::atomic<bool> g_track_alloc{false};

extern "C" {
void* __real_malloc(size_t sz);
void* __real_calloc(size_t n, size_t sz);
void* __real_realloc(void* p, size_t sz);
void* __wrap_malloc(size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_malloc(sz);
}
void* __wrap_calloc(size_t n, size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_calloc(n, sz);
}
void* __wrap_realloc(void* p, size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    return __real_realloc(p, sz);
}
}

void* operator new(size_t sz) {
    if (g_track_alloc.load(std::memory_order_relaxed)) {
        g_alloc_calls.fetch_add(1, std::memory_order_relaxed);
    }
    if (void* p = __real_malloc(sz ? sz : 1)) {
        return p;
    }
    throw std::bad_alloc();
}
void* operator new[](size_t sz) { return ::operator new(sz); }
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, size_t) noexcept { std::free(p); }
void operator delete[](void* p) noexcept { std::free(p); }
void operator delete[](void* p, size_t) noexcept { std::free(p); }

#ifndef T8_CP_PROF_DEFAULT
#define T8_CP_PROF_DEFAULT 0
#endif

static void EmulateLiftVcPresentMark() {
    T8::CpProf::Reset();
}

int main() {
    using namespace T8::CpProf;
    static_assert(sizeof(State) <= 64 * 1024, "State exceeds 64 KiB");

    SetEnabled(T8_CP_PROF_DEFAULT != 0);
    BindCpThread();

#if T8_CP_PROF_DEFAULT == 0
    assert(!IsEnabled());
    g_alloc_calls.store(0, std::memory_order_relaxed);
    g_track_alloc.store(true, std::memory_order_release);
    for (int i = 0; i < 100; ++i) {
        T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
        RecordDraw();
    }
    EmulateLiftVcPresentMark();
    const Snapshot off_snap = CaptureSnapshot(true);
    g_track_alloc.store(false, std::memory_order_release);
    assert(!off_snap.enabled);
    assert(off_snap.draws == 0);
    assert(off_snap.calls[ID_PipelineCache_GetGraphicsPipeline] == 0);
    assert(g_alloc_calls.load(std::memory_order_relaxed) == 0);
    std::printf("[cp-prof-off] PASS allocs=0\n");
#else
    assert(IsEnabled());
    // 1. Pre-tramo=1 work (menu / loading before Normandy mark)
    Reset();
    for (int i = 0; i < 15; ++i) {
        T8_CP_PROF_SCOPE(Liverpool_ProcessCommands);
        {
            T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
            RecordDraw();
        }
        if ((i % 3) == 0) {
            RecordSubmit();
        }
    }
    const Snapshot pre = CaptureSnapshot(false);
    assert(pre.enabled);
    assert(pre.draws == 15);
    assert(pre.submits == 5);
    assert(pre.calls[ID_PipelineCache_GetGraphicsPipeline] == 15);

    // 2. tramo=1 mark triggers T8::CpProf::Reset() -> zeroed Normandy start
    EmulateLiftVcPresentMark();
    const Snapshot after_mark = CaptureSnapshot(false);
    assert(after_mark.draws == 0);
    assert(after_mark.submits == 0);
    assert(after_mark.dispatches == 0);
    assert(after_mark.unmatched == 0);
    assert(after_mark.overflow == 0);
    for (uint32_t id = 0; id < kNumScopes; ++id) {
        assert(after_mark.calls[id] == 0);
        assert(after_mark.total_ns[id] == 0);
        assert(after_mark.self_ns[id] == 0);
    }

    // 3. Normandy measurement phase: zero allocs
    g_alloc_calls.store(0, std::memory_order_relaxed);
    g_track_alloc.store(true, std::memory_order_release);
    for (int i = 0; i < 40; ++i) {
        T8_CP_PROF_SCOPE(Rasterizer_Draw);
        {
            T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
            volatile uint64_t sink = 0;
            for (int j = 0; j < 200; ++j) {
                sink += uint64_t(j);
            }
        }
        RecordDraw();
    }
    g_track_alloc.store(false, std::memory_order_release);
    assert(g_alloc_calls.load(std::memory_order_relaxed) == 0);
    const Snapshot normandy = CaptureSnapshot(true);
    assert(normandy.draws == 40);
    assert(normandy.calls[ID_PipelineCache_GetGraphicsPipeline] == 40);
    assert(normandy.calls[ID_Rasterizer_Draw] == 40);
    assert(normandy.unmatched == 0);
    assert(normandy.overflow == 0);

    // 4. Cross-thread Reset() while CP thread actively enters/exits nested scopes
    SetEnabled(true);
    std::atomic<bool> start_post_reset{false};
    std::thread mark_thread([&]() {
        std::this_thread::sleep_for(std::chrono::milliseconds(5));
        EmulateLiftVcPresentMark();
        start_post_reset.store(true, std::memory_order_release);
    });
    uint64_t post_iters = 0;
    while (!start_post_reset.load(std::memory_order_acquire)) {
        T8_CP_PROF_SCOPE(Liverpool_ProcessCommands);
        {
            T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
            RecordDraw();
        }
    }
    // Drain one frame cycle after reset ack so pending_reset finishes at depth 0
    for (int i = 0; i < 12; ++i) {
        T8_CP_PROF_SCOPE(Liverpool_ProcessCommands);
        {
            T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
            RecordDraw();
        }
        ++post_iters;
    }
    mark_thread.join();
    const Snapshot post = CaptureSnapshot(true);
    assert(post.unmatched == 0);
    assert(post.overflow == 0);
    assert(post.draws >= post_iters && post.draws <= post_iters + 4);
    assert(post.calls[ID_PipelineCache_GetGraphicsPipeline] == post.draws);
    std::printf("[cp-prof-on] PASS pre_draws=%llu normandy_draws=%llu post_draws=%llu allocs=0\n",
                static_cast<unsigned long long>(pre.draws),
                static_cast<unsigned long long>(normandy.draws),
                static_cast<unsigned long long>(post.draws));
#endif
    return 0;
}
'''


def run_cpprof_tests(tmpdir: Path):
    src = tmpdir / 'test_cpprof.cpp'
    src.write_text(CP_PROF_TEST_CPP)
    for val, label in [(0, 'off'), (1, 'on')]:
        exe = tmpdir / f'test_cpprof_{label}'
        subprocess.run([
            'g++', '-O2', '-std=gnu++23', '-Wall', '-Wextra', '-Werror',
            f'-DT8_CP_PROF_DEFAULT={val}',
            f'-I{BASE_INC}', str(src), '-o', str(exe),
            '-lpthread', '-Wl,--wrap=malloc', '-Wl,--wrap=calloc', '-Wl,--wrap=realloc',
        ], check=True)
        out = subprocess.check_output([str(exe)], text=True).strip()
        print(out, flush=True)


def run_aarch64_checks(tmpdir: Path, full: bool):
    tc = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
    libounce = Path('/opt/devkitpro/libounce/include')
    if not Path(tc + 'g++').exists() or not libounce.exists():
        print('[aarch64] SKIP (devkitA64 not found)')
        return
    src = tmpdir / 'a64_cp.cpp'
    src.write_text(
        '#define T8_CP_PROF_DEFINE_STATE\n'
        '#include "t8_cp_scope_prof.h"\n'
        'extern "C" void mark_cb() { T8::CpProf::Reset(); }\n'
        'extern "C" void hot_cb() { T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline); T8::CpProf::RecordDraw(); }\n'
    )
    for val in (0, 1):
        obj = tmpdir / f'a64_cp_{val}.o'
        subprocess.run([
            tc + 'g++', '-O2', '-std=gnu++23', '-Wall', '-Wextra', '-Werror',
            '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-D__SWITCH__', '-D__SWITCH2__',
            f'-DT8_CP_PROF_DEFAULT={val}',
            f'-I{BASE_INC}', f'-isystem{libounce}',
            '-c', str(src), '-o', str(obj),
        ], check=True)
    print('[aarch64-cp-prof] PASS (-DT8_CP_PROF_DEFAULT=0 and 1 cleanly compiled with -Werror)', flush=True)

    if not full:
        return
    S = str(ROOT)
    flags = [
        '-std=gnu++23', '-O2', '-DNDEBUG', '-D__SWITCH__', '-D__SWITCH2__',
        '-DFMT_HEADER_ONLY', '-DSPDLOG_HEADER_ONLY', '-DVULKAN_HPP_ENABLE_DYNAMIC_LOADER_TOOL=0',
        '-DFMT_USE_NONTYPE_TEMPLATE_ARGS=0',
        '-DT577_ENABLE=1', '-DT3367_BLACKBOX_GUARD=1', '-DR0V3_SOURCE_COMMIT="t3916ctrl"',
        '-DLIFT_T73_SIX_CORE', '-DLIFT_SYNC_CHECKS',
        '-DT292_BUFFER_GC=1', '-DT292_BUDGET_MIB=0', '-DME1_HOST_IMPORT_BUFFERS=1', '-DXBYAK_DONT_USE_MMAP',
        '-mcpu=cortex-a78c+crypto', '-mtp=soft', '-fPIE', '-mno-outline-atomics', '-Wno-attributes',
        '-I' + S + '/renderer/base133/layers/01', '-I' + S + '/renderer/base133/layers/02',
        '-I' + S + '/renderer/base133/layers/03', '-I' + S + '/renderer/base133/layers/04',
        '-I' + S + '/renderer/base133/layers/05', '-I' + S + '/renderer/base133/layers/06',
        '-I' + S + '/renderer/base133/layers/08', '-I' + S + '/renderer/base133/layers/09',
        '-I' + S + '/renderer/base133/base',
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
        ('a64_back_off.o', S + '/renderer/base133/layers/01/backend.cpp', ['-DT8_CP_PROF_DEFAULT=0']),
        ('a64_back_on.o', S + '/renderer/base133/layers/01/backend.cpp', ['-DT8_CP_PROF_DEFAULT=1']),
    ]
    for oname, src_f, extra in tus:
        subprocess.run([tc + 'g++', *flags, *extra, '-c', src_f, '-o', str(tmpdir / oname)], check=True)
        print(f'[aarch64-tu] PASS {oname}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--aarch64-full', action='store_true',
                    help='Also cross-compile modified Control AArch64 translation units')
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as d:
        tmpdir = Path(d)
        run_cpprof_tests(tmpdir)
        run_aarch64_checks(tmpdir, args.aarch64_full)


if __name__ == '__main__':
    main()
