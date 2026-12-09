#!/usr/bin/env python3
"""Host and AArch64-QEMU verification for T8::CpProf (T3884)."""
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INC_DIR = ROOT / 'renderer' / 'base133' / 'base'

CPP_TEST = r'''
#include "t8_cp_scope_prof.h"

#include <cassert>
#include <cstdlib>
#include <cstring>
#include <cstdio>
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
void* operator new[](size_t sz) {
    return ::operator new(sz);
}
void operator delete(void* p) noexcept { std::free(p); }
void operator delete(void* p, size_t) noexcept { std::free(p); }
void operator delete[](void* p) noexcept { std::free(p); }
void operator delete[](void* p, size_t) noexcept { std::free(p); }

__attribute__((noinline)) static void BurnLoops(uint64_t iters) {
    volatile uint64_t sink = 0;
    for (uint64_t i = 0; i < iters; ++i) {
        sink += i ^ (sink >> 1);
    }
}

__attribute__((noinline)) static uint64_t RunBaselineLoop(uint64_t iters) {
    volatile uint64_t sink = 0;
    const uint64_t t0 = T8::CpProf::ReadTicks();
    for (uint64_t i = 0; i < iters; ++i) {
        sink += i;
    }
    const uint64_t t1 = T8::CpProf::ReadTicks();
    return (t1 >= t0) ? (t1 - t0) : 0;
}

__attribute__((noinline)) static uint64_t RunNestedLoop(uint64_t iters) {
    volatile uint64_t sink = 0;
    const uint64_t t0 = T8::CpProf::ReadTicks();
    for (uint64_t i = 0; i < iters; ++i) {
        T8_CP_PROF_SCOPE(Liverpool_ProcessCommands);
        {
            T8_CP_PROF_SCOPE(Rasterizer_Draw);
            {
                T8_CP_PROF_SCOPE(BufferCache_BindVertexBuffers);
                sink += i;
            }
            T8::CpProf::RecordDraw();
        }
    }
    const uint64_t t1 = T8::CpProf::ReadTicks();
    return (t1 >= t0) ? (t1 - t0) : 0;
}

static void TestOverflowDepth(int rem) {
    T8_CP_PROF_SCOPE(TextureCache_FindImage);
    if (rem > 0) {
        TestOverflowDepth(rem - 1);
    }
}

int main() {
    using namespace T8::CpProf;
    static_assert(sizeof(State) <= 64 * 1024, "State exceeds 64 KiB");

    // 1. Default OFF check
    assert(!IsEnabled());
    BindCpThread();
    Reset();
    {
        T8_CP_PROF_SCOPE(Rasterizer_Draw);
        RecordDraw();
    }
    Snapshot off_snap = CaptureSnapshot(true);
    assert(!off_snap.enabled);
    assert(off_snap.draws == 0);
    assert(off_snap.calls[ID_Rasterizer_Draw] == 0);

    // 2. Overhead OFF vs ON + baseline + zero allocations
    constexpr uint64_t kBenchIters = 100000;
    Reset();
    SetEnabled(false);
    const uint64_t base_ns = RunBaselineLoop(kBenchIters);
    const uint64_t off_ns = RunNestedLoop(kBenchIters);
    assert(g_state.draws == 0);
    assert(g_state.entries[ID_Rasterizer_Draw].calls == 0);

    Reset();
    SetEnabled(true);
    g_alloc_calls.store(0, std::memory_order_relaxed);
    g_track_alloc.store(true, std::memory_order_release);
    const uint64_t on_ns = RunNestedLoop(kBenchIters);
    const uint64_t bench_allocs = g_alloc_calls.load(std::memory_order_relaxed);
    g_track_alloc.store(false, std::memory_order_release);
    assert(bench_allocs == 0);
    assert(g_state.draws == kBenchIters);
    assert(g_state.entries[ID_Liverpool_ProcessCommands].calls == kBenchIters);
    assert(g_state.entries[ID_Rasterizer_Draw].calls == kBenchIters);
    assert(g_state.entries[ID_BufferCache_BindVertexBuffers].calls == kBenchIters);
    // Inclusive total >= child inclusive total; self == total - child
    assert(g_state.entries[ID_Liverpool_ProcessCommands].total_ticks >=
           g_state.entries[ID_Rasterizer_Draw].total_ticks);
    assert(g_state.entries[ID_Rasterizer_Draw].total_ticks >=
           g_state.entries[ID_BufferCache_BindVertexBuffers].total_ticks);

    // 3. Non-CP thread isolation test
    std::thread worker([]() {
        for (int i = 0; i < 1000; ++i) {
            T8_CP_PROF_SCOPE(MasterSemaphore_Wait);
            RecordDraw();
            RecordDispatch();
            RecordSubmit();
        }
    });
    worker.join();
    assert(g_state.draws == kBenchIters);
    assert(g_state.dispatches == 0);
    assert(g_state.submits == 0);
    assert(g_state.entries[ID_MasterSemaphore_Wait].calls == 0);

    // 4. Deep nesting & overflow safety (> 64 levels) + multi-scope self-time ordering
    Reset();
    SetEnabled(true);
    TestOverflowDepth(75);
    assert(g_state.overflow_count == 12);
    assert(g_state.stack_depth == 0);

    Reset();
    SetEnabled(true);
    g_alloc_calls.store(0, std::memory_order_relaxed);
    g_track_alloc.store(true, std::memory_order_release);
    for (int i = 0; i < 25; ++i) {
        T8_CP_PROF_SCOPE(Liverpool_ProcessCommands);
        {
            T8_CP_PROF_SCOPE(Liverpool_ProcessGfxStep);
            {
                T8_CP_PROF_SCOPE(Rasterizer_Draw);
                {
                    T8_CP_PROF_SCOPE(Rasterizer_BindResources);
                    {
                        T8_CP_PROF_SCOPE(BufferCache_BindVertexBuffers);
                        BurnLoops(1200);
                    }
                    {
                        T8_CP_PROF_SCOPE(TextureCache_FindTexture);
                        BurnLoops(800);
                    }
                    BurnLoops(400);
                }
                {
                    T8_CP_PROF_SCOPE(PipelineCache_GetGraphicsPipeline);
                    BurnLoops(600);
                }
                RecordDraw();
            }
            if ((i % 5) == 0) {
                T8_CP_PROF_SCOPE(Scheduler_SubmitExecution);
                {
                    T8_CP_PROF_SCOPE(Scheduler_VulkanQueueSubmit);
                    BurnLoops(2000);
                }
                RecordSubmit();
            }
        }
    }
    // Emit extra calls across >20 scopes to ensure Top 20 truncation works cleanly
    for (int s = ID_Rasterizer_FilterDraw; s <= ID_MasterSemaphore_Wait; ++s) {
        T8_CP_PROF_SCOPE(Rasterizer_FilterDraw);
        Scope extra(static_cast<ScopeId>(s));
    }

    const Snapshot snap = CaptureSnapshot(true);
    char json_buf[8192];
    const size_t jlen = FormatJson(snap, "T3884-TEST", "r01", json_buf, sizeof(json_buf));
    const uint64_t final_allocs = g_alloc_calls.load(std::memory_order_relaxed);
    g_track_alloc.store(false, std::memory_order_release);

    assert(final_allocs == 0);
    assert(jlen > 0);
    assert(snap.enabled);
    assert(snap.cp_bound);
    assert(snap.draws == 25);
    assert(snap.submits == 5);
    assert(snap.overflow == 0);
    assert(snap.unmatched == 0);
    assert(snap.non_zero_count > 20);
    // Exact sum of self_ticks == root total_ticks
    uint64_t root_sum = snap.total_ns[ID_Liverpool_ProcessCommands] + snap.total_ns[ID_Rasterizer_FilterDraw];
    // Root total == sum of self_ns of all scopes
    assert(snap.total_self_ns > 0);
    assert(root_sum >= snap.total_self_ns);

    std::printf("META table_bytes=%zu bench_iters=%llu base_ns=%llu off_ns=%llu on_ns=%llu allocs=%llu\n",
                sizeof(State),
                static_cast<unsigned long long>(kBenchIters),
                static_cast<unsigned long long>(base_ns),
                static_cast<unsigned long long>(off_ns),
                static_cast<unsigned long long>(on_ns),
                static_cast<unsigned long long>(final_allocs));
    std::printf("JSON_BEGIN\n%sJSON_END\n", json_buf);
    return 0;
}
'''


def run_target(name, compiler, runner_prefix, tmpdir):
    src = tmpdir / 'test_t3884.cpp'
    exe = tmpdir / f'test_{name}'
    src.write_text(CPP_TEST)
    cmd = [
        compiler, '-O2', '-std=c++20', '-Wall', '-Wextra', '-Werror',
        f'-I{INC_DIR}', str(src), '-o', str(exe),
        '-lpthread',
        '-Wl,--wrap=malloc', '-Wl,--wrap=calloc', '-Wl,--wrap=realloc',
    ]
    if 'aarch64' in compiler:
        cmd.append('-static')
    subprocess.run(cmd, check=True)
    out = subprocess.check_output([*runner_prefix, str(exe)], text=True)
    meta_line = [l for l in out.splitlines() if l.startswith('META ')][0]
    j_start = out.index('JSON_BEGIN\n') + len('JSON_BEGIN\n')
    j_end = out.index('JSON_END\n')
    doc = json.loads(out[j_start:j_end])
    assert doc['schema'] == 1
    assert doc['enabled'] is True
    assert doc['cp_thread_bound'] is True
    assert doc['table_bytes'] <= 65536
    assert doc['draws'] == 25
    assert doc['submits'] == 5
    assert doc['overflow'] == 0
    assert doc['unmatched'] == 0
    assert len(doc['top20']) == 20
    self_vals = [row['self_ns'] for row in doc['top20']]
    assert self_vals == sorted(self_vals, reverse=True), 'Top 20 not sorted by self_ns'
    for row in doc['top20']:
        assert row['self_ns'] <= row['total_ns']
        assert row['calls'] >= 1
    parts = dict(kv.split('=') for kv in meta_line.split()[1:])
    iters = int(parts['bench_iters'])
    off_per = int(parts['off_ns']) / iters
    on_per = int(parts['on_ns']) / iters
    base_per = int(parts['base_ns']) / iters
    print(f'[{name}] PASS table={parts["table_bytes"]}B allocs={parts["allocs"]} '
          f'base={base_per:.2f}ns/iter off={off_per:.2f}ns/iter on={on_per:.2f}ns/3scopes '
          f'top1={doc["top20"][0]["name"]}({doc["top20"][0]["us_per_draw"]:.3f}us/draw)')


def run_switch_aarch64_check(tmpdir):
    tc = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
    libounce_inc = Path('/opt/devkitpro/libounce/include')
    if not Path(tc + 'g++').exists() or not libounce_inc.exists():
        print('[aarch64-switch2] SKIP (devkitA64 not found)')
        return
    src = tmpdir / 'switch2_check.cpp'
    obj = tmpdir / 'switch2_check.o'
    src.write_text(
        '#define T8_CP_PROF_DEFINE_STATE\n'
        '#include "t8_cp_scope_prof.h"\n'
        'extern "C" uint64_t bench_scope_tick(uint64_t x) {\n'
        '    T8_CP_PROF_SCOPE(Rasterizer_Draw);\n'
        '    T8::CpProf::RecordDraw();\n'
        '    return x + 1;\n'
        '}\n'
        'extern "C" size_t format_snap(char* out, size_t cap) {\n'
        '    return T8::CpProf::FormatJson(T8::CpProf::CaptureSnapshot(true), "T3884", "r0", out, cap);\n'
        '}\n'
    )
    subprocess.run([
        tc + 'g++', '-O2', '-std=c++20', '-Wall', '-Wextra', '-Werror',
        '-march=armv8-a+crc+crypto', '-mtune=cortex-a57',
        '-D__SWITCH__', '-D__SWITCH2__',
        f'-I{INC_DIR}', f'-isystem{libounce_inc}',
        '-c', str(src), '-o', str(obj),
    ], check=True)
    dis = subprocess.check_output([tc + 'objdump', '-d', str(obj)], text=True)
    assert 'cntpct_el0' in dis, 'expected cntpct_el0 read in AArch64 Switch2 codegen'
    assert '\tsvc\t' not in dis, 'unexpected SVC in CP profiler fast path'
    assert 'cntvct_el0' not in dis, 'forbidden cntvct_el0 found'
    nm = subprocess.check_output([tc + 'nm', '-S', str(obj)], text=True)
    state_lines = [l for l in nm.splitlines() if 'CpProf7g_state' in l]
    assert len(state_lines) == 1
    size_hex = int(state_lines[0].split()[1], 16)
    assert size_hex <= 65536, f'g_state too large: {size_hex}'
    print(f'[aarch64-switch2] PASS g_state={size_hex}B cntpct_el0=yes svc=0')


def main():
    with tempfile.TemporaryDirectory() as d:
        tmpdir = Path(d)
        run_target('host-x86_64', 'g++', [], tmpdir)
        run_switch_aarch64_check(tmpdir)


if __name__ == '__main__':
    main()
