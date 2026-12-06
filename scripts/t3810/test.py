from pathlib import Path
import hashlib
import json
import subprocess
import time

W = Path(__file__).resolve().parents[2]
O = W / 'out/t3810'
O.mkdir(parents=True, exist_ok=True)
B = Path('/tmp/me1-build/t3810')
B.mkdir(parents=True, exist_ok=True)

prefix = Path('/home/icasula/e3-t235-arm-toolchain/root/usr/aarch64-linux-gnu')
inc = prefix / 'include/c++/13'
base_flags = [
    'clang++-19',
    '--target=aarch64-linux-gnu',
    '-std=c++23',
    '-O1',
    '-Wall',
    '-Wextra',
    '-pthread',
    '-DR0V3_TEST',
    '-DR0FN_STANDALONE',
    '-nostdinc++',
    '-isystem', str(inc),
    '-isystem', str(inc / 'aarch64-linux-gnu'),
    '-isystem', str(inc / 'backward'),
    '-I' + str(W / 'renderer/base133/layers/01'),
    '-I' + str(W / 'runtime/switch/source/t2736'),
]
libstdcxx = '/home/icasula/e3-t235-arm-toolchain/root/usr/lib/gcc-cross/aarch64-linux-gnu/13/libstdc++.a'


def build_elf(tag: str, extra_defs: list[str]) -> Path:
    fx_obj = B / f'fixture_{tag}.o'
    pr_obj = B / f'fn_profile_{tag}.o'
    elf = B / f'fixture_{tag}.elf'
    cmd_fx = base_flags + extra_defs + ['-finstrument-functions', '-c', str(W / 'scripts/t3810/fixture.cpp'), '-o', str(fx_obj)]
    cmd_pr = base_flags + extra_defs + ['-c', str(W / 'runtime/switch/source/t2736/fn_profile.cpp'), '-o', str(pr_obj)]
    p1 = subprocess.run(cmd_fx, capture_output=True, text=True)
    (O / f'compile_fx_{tag}.log').write_text(p1.stdout + p1.stderr)
    assert p1.returncode == 0, p1.stderr
    p2 = subprocess.run(cmd_pr, capture_output=True, text=True)
    (O / f'compile_pr_{tag}.log').write_text(p2.stdout + p2.stderr)
    assert p2.returncode == 0, p2.stderr
    # fn_profile.cpp uses no libstdc++ symbols; libstdc++.a + -pthread are needed only for std::thread in fixture.cpp.
    link = ['aarch64-linux-gnu-gcc', '-pthread', str(fx_obj), str(pr_obj), libstdcxx, '-lm', '-o', str(elf)]
    subprocess.run(link, check=True)
    return elf


def assert_reconciled(d: dict) -> None:
    total_cpu = d['last_ticks'] - d['first_ticks']
    total_wall = d['last_wall_ns'] - d['first_wall_ns']
    assert sum(b['cpu_ticks'] for b in d['scope']) == total_cpu
    assert sum(b['wall_ns'] for b in d['scope']) == total_wall

    fn_cpu = sum(
        f['self']['cpu_ticks'] + f['wait']['cpu_ticks'] + f['driver']['cpu_ticks']
        for f in d['functions']
    )
    fn_wall = sum(
        f['self']['wall_ns'] + f['wait']['wall_ns'] + f['driver']['wall_ns']
        for f in d['functions']
    )
    for extra in (d['unattributed'], d['overflow_fn']):
        fn_cpu += extra['self']['cpu_ticks'] + extra['wait']['cpu_ticks'] + extra['driver']['cpu_ticks']
        fn_wall += extra['self']['wall_ns'] + extra['wait']['wall_ns'] + extra['driver']['wall_ns']
    fn_cpu += d['hook_cost']['cpu_ticks'] + d['gap']['cpu_ticks']
    fn_wall += d['hook_cost']['wall_ns'] + d['gap']['wall_ns']
    assert fn_cpu == total_cpu, (fn_cpu, total_cpu)
    assert fn_wall == total_wall, (fn_wall, total_wall)


elf_default = build_elf('default', [])
elf_small = build_elf('small', ['-DT3810_FN_CAP=8', '-DT3810_STACK_CAP=4', '-DT3810_SCOPE_CAP=4'])

run_id = str(time.time_ns())
rows = []

cases = [
    ('off', elf_default),
    ('nesting', elf_default),
    ('waits', elf_default),
    ('pause_resume', elf_default),
    ('foreign_thread', elf_default),
    ('overflow_stack', elf_small),
    ('overflow_table', elf_small),
]

for mode, elf in cases:
    tag = hashlib.sha256(elf.read_bytes()).hexdigest()[:12]
    dest = O / f'{mode}-{run_id}-{tag}'
    out = Path(str(dest) + '.fn_profile.json')
    assert not out.exists()
    d = None
    try:
        p = subprocess.run(
            ['qemu-aarch64-static', '-cpu', 'cortex-a53', '-L', '/usr/aarch64-linux-gnu', str(elf), str(dest), mode],
            capture_output=True,
            text=True,
            timeout=60,
        )
        (O / f'{mode}.log').write_text(p.stdout + p.stderr)
        assert p.returncode == 0, f'rc={p.returncode}: {p.stderr}'

        if mode == 'off':
            assert not out.exists(), f'unexpected output file {out}'
            rows.append(dict(mode=mode, status='PASS'))
            print('PASS', mode, flush=True)
            continue

        d = json.loads(out.read_text())
        assert_reconciled(d)
        assert d['clock']['cpu'] != d['clock']['wall'], f"clocks must differ: {d['clock']}"

        if mode == 'nesting':
            assert d['complete'] is True, f"expected complete=True, got {d['complete']}"
            fns = sorted(d['functions'], key=lambda r: r['self']['cpu_ticks'], reverse=True)
            assert len(fns) == 3, f'expected 3 functions, got {len(fns)}'
            assert fns[0]['calls'] == 2 and fns[0]['self']['cpu_ticks'] == 240 and fns[0]['self']['wall_ns'] == 480, (
                f"expected fn0 calls=2 cpu=240 wall=480, got {fns[0]}"
            )
            assert fns[1]['calls'] == 1 and fns[1]['self']['cpu_ticks'] == 50 and fns[1]['self']['wall_ns'] == 100, (
                f"expected fn1 calls=1 cpu=50 wall=100, got {fns[1]}"
            )
            assert fns[2]['calls'] == 1 and fns[2]['self']['cpu_ticks'] == 30 and fns[2]['self']['wall_ns'] == 60, (
                f"expected fn2 calls=1 cpu=30 wall=60, got {fns[2]}"
            )
            assert d['hook_cost']['cpu_ticks'] > 0, f"expected hook_cost.cpu_ticks > 0, got {d['hook_cost']}"
            assert d['hook_cost']['wall_ns'] > d['hook_cost']['cpu_ticks'], (
                f"expected hook_cost.wall_ns > cpu_ticks, got {d['hook_cost']}"
            )

        elif mode == 'waits':
            assert d['complete'] is True, f"expected complete=True, got {d['complete']}"
            assert d['waits']['wait_reg_mem']['calls'] == 1, d['waits']
            assert d['waits']['wait_reg_mem']['wall_ns'] >= 1000, d['waits']
            assert d['waits']['wait_reg_mem']['cpu_ticks'] < d['waits']['wait_reg_mem']['wall_ns'], d['waits']
            assert d['waits']['scheduler_wait']['calls'] == 1, d['waits']
            assert d['waits']['queue_flush']['calls'] == 1, d['waits']
            assert d['driver_cost']['calls'] == 1, d['driver_cost']
            assert d['driver_cost']['cpu_ticks'] >= 80, d['driver_cost']
            assert d['driver_cost']['wall_ns'] >= 160, d['driver_cost']
            wait_fns = [f for f in d['functions'] if f['wait']['cpu_ticks'] > 0]
            drv_fns = [f for f in d['functions'] if f['driver']['cpu_ticks'] > 0]
            assert len(wait_fns) >= 1 and any(f['self']['cpu_ticks'] == 0 for f in wait_fns), wait_fns
            assert len(drv_fns) >= 1 and any(f['self']['cpu_ticks'] == 0 and f['driver']['cpu_ticks'] >= 80 for f in drv_fns), drv_fns

        elif mode == 'pause_resume':
            assert d['complete'] is True, f"expected complete=True, got {d['complete']}"
            assert d['gap']['cpu_ticks'] >= 500, d['gap']
            assert d['gap']['wall_ns'] >= 5000, d['gap']
            self_cpu = sum(f['self']['cpu_ticks'] for f in d['functions'])
            assert self_cpu == 40, f'expected self_cpu=40, got {self_cpu}'

        elif mode == 'foreign_thread':
            assert d['complete'] is True, f"expected complete=True, got {d['complete']}"
            assert len(d['foreign_threads']) == 1, d['foreign_threads']
            assert d['foreign_threads'][0]['calls'] >= 2, d['foreign_threads']
            assert d['foreign_threads'][0]['cpu_ticks'] is None, d['foreign_threads']
            assert len(d['functions']) == 1, d['functions']
            fn0 = d['functions'][0]
            assert fn0['calls'] == 1 and fn0['self']['cpu_ticks'] == 30 and fn0['self']['wall_ns'] == 60, (
                f'expected only main-thread fn_c (calls=1 cpu=30 wall=60), got {fn0}'
            )

        elif mode == 'overflow_stack':
            assert d['complete'] is False, f"expected complete=False, got {d['complete']}"
            assert d['overflow'] is True, d['overflow']
            assert d['stack_overflow'] is True, d['stack_overflow']
            assert d['stack_underflow'] is False, d['stack_underflow']
            assert d['stack_mismatch'] is False, d['stack_mismatch']
            assert d['overflow_counts']['stack_depth_calls'] == 4, d['overflow_counts']

        elif mode == 'overflow_table':
            assert d['complete'] is False, f"expected complete=False, got {d['complete']}"
            assert d['overflow'] is True, d['overflow']
            assert d['table_overflow'] is True, d['table_overflow']
            assert d['overflow_counts']['table_full_calls'] > 0, d['overflow_counts']
            assert d['overflow_fn']['calls'] > 0, d['overflow_fn']
            assert len(d['functions']) <= 8, len(d['functions'])

        rows.append(dict(
            mode=mode,
            status='PASS',
            complete=d['complete'],
            functions=len(d['functions']),
            evidence=str(out),
            sha256=hashlib.sha256(out.read_bytes()).hexdigest(),
        ))
        print('PASS', mode, flush=True)
    except Exception as exc:
        row = dict(
            mode=mode,
            status='FAIL',
            error=str(exc),
            evidence=str(out) if out.exists() else None,
        )
        if d is not None:
            row['actual_summary'] = dict(
                complete=d.get('complete'),
                functions=d.get('functions'),
                hook_cost=d.get('hook_cost'),
                unattributed=d.get('unattributed'),
                gap=d.get('gap'),
            )
        rows.append(row)
        print('FAIL', mode, exc, flush=True)

all_pass = all(r['status'] == 'PASS' for r in rows)
(O / 'test.json').write_text(json.dumps(dict(status='PASS_QEMU' if all_pass else 'FAIL_QEMU', rows=rows), indent=2) + '\n')
print('ALL_PASS' if all_pass else 'HAS_FAILURES', len(rows))
if not all_pass:
    raise SystemExit(1)
