"""Offline CPU profile from captured logs: symbolize HOST_SAMPLE / HOST_TSAMPLE pcs with the run's ELF."""
import re, sys, bisect, subprocess, collections, json
def syms(elf):
    out = subprocess.check_output(['aarch64-linux-gnu-nm', '-n', '--defined-only', elf], text=True)
    a = []; n = []
    for l in out.splitlines():
        p = l.split()
        if len(p) == 3 and p[1] in 'TtWw': a.append(int(p[0], 16)); n.append(p[2])
    return a, n
def name(a, n, pc):
    i = bisect.bisect_right(a, pc) - 1
    return n[i] if i >= 0 else '?'
def cat(s):
    if s.startswith('_fn_0x') or s.startswith('fn_') or s.startswith('code_') or re.match(r'_?sub_[0-9a-f]+', s): return 'guest-lifted'
    if any(k in s for k in ('recomp_lookup', 'dispatch_guest', '_recomp_dispatch', 'recomp_indirect', 'lift_dispatch', 'dispatch_gen', 'me1_diag_block', 'lift_quota')): return 'dispatch/lookup'
    if any(k in s for k in ('pthread_mutex', 'pthread_cond', '__lll', 'futex', 'lift_mutex', 'lift_cond', 'sem_', '__pthread', 'lll_')): return 'sync(libc/lift)'
    if any(k in s for k in ('me1_yield', 'lift_spin', 'sched_yield', 'native_', 'lift_threads', 'me1_thread', 'thread_', 'ctx_switch', 'nanosleep', 'clock_nanosleep', '__nanosleep', 'usleep')): return 'threads/yield/sleep'
    if any(k in s for k in ('memcpy', 'memset', 'memmove', 'lift_fast_mem', 'strlen', 'memcmp')): return 'mem*'
    if any(k in s for k in ('hle', 'sh_call', 'sce', 'shim', 'me1_io', 'libc_', 'host_sh', 'call_guest', 'guest_call', 'trampoline', 'fast_hle')): return 'HLE/shims'
    if any(k in s for k in ('vc_', 'lift_render', 'pm4', 'gnm', 'videoout', 'equeue', 'VcMock', 'vc_mock')): return 'gfx/pm4/mock'
    if any(k in s for k in ('oodle', 'ooz', 'Kraken', 'Leviathan', 'Mermaid', 'bink')): return 'oodle/bink'
    if any(k in s for k in ('syscall', '__libc', '_IO_', 'write', 'printf', 'read')): return 'libc/syscall/io'
    return 'other'
runs = json.loads(sys.argv[1])
res = {}
for label, (log, elf) in runs.items():
    a, n = syms(elf)
    main = collections.Counter(); mc = collections.Counter(); tsym = collections.Counter(); tc = collections.Counter(); ts = 0
    for l in open(log, errors='replace'):
        if l.startswith('HOST_SAMPLE '):
            m = re.search(r'host_pc=0x([0-9a-f]+)', l)
            if m: s = name(a, n, int(m.group(1), 16)); main[s] += 1; mc[cat(s)] += 1
        elif l.startswith('HOST_TSAMPLE '):
            m = re.search(r' pc=0x([0-9a-f]+)', l)
            if m: s = name(a, n, int(m.group(1), 16)); tsym[s] += 1; tc[cat(s)] += 1; ts += 1
    tot = sum(main.values())
    print(f'=== {label}: HOST_SAMPLE {tot}')
    for k, v in mc.most_common(): print(f'  {k:22s} {v:5d} {100*v/tot:5.1f}%')
    print('  top symbols:', ', '.join(f'{k}:{v}' for k, v in main.most_common(12)))
    if ts:
        print(f'  HOST_TSAMPLE {ts} (all threads):')
        for k, v in tc.most_common(): print(f'    {k:22s} {v:6d} {100*v/ts:5.1f}%')
        print('    top:', ', '.join(f'{k}:{v}' for k, v in tsym.most_common(14)))
    res[label] = dict(samples=tot, cats=dict(mc), top=main.most_common(25), tsamples=ts, tcats=dict(tc), ttop=tsym.most_common(25))
json.dump(res, open(sys.argv[2], 'w'), indent=1)
