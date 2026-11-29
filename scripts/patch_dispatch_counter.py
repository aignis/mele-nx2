#!/usr/bin/env python3
"""Gate diagnostics in sealed tables; retain entries and cumulative sampled-call ABI."""
import sys
s = sys.stdin.read()
legacy = """    recomp_lookup_calls++;
    if (recomp_sample_enabled && (recomp_lookup_calls & 0xFFFFul) == 0)
        recomp_note_target(rip, recomp_lookup_calls);"""
atomic = '    unsigned long calls = __atomic_add_fetch(&recomp_lookup_calls, 1, __ATOMIC_RELAXED);\n    if (__atomic_load_n(&recomp_sample_enabled, __ATOMIC_RELAXED) && (calls & 0xFFFFul) == 0)\n        recomp_note_target(rip, calls);'
sampled = '    if (__atomic_load_n(&recomp_sample_enabled, __ATOMIC_RELAXED)) {\n        unsigned long calls = __atomic_add_fetch(&recomp_lookup_calls, 1, __ATOMIC_RELAXED);\n        if ((calls & 0xFFFFul) == 0)\n            recomp_note_target(rip, calls);\n    }'
if s.count(sampled) == 1 and legacy not in s and atomic not in s:
    pass
elif s.count(legacy) == 1 and atomic not in s and sampled not in s:
    s = s.replace(legacy, sampled)
elif s.count(atomic) == 1 and legacy not in s and sampled not in s:
    s = s.replace(atomic, sampled)
else:
    raise SystemExit("unrecognized dispatch counter; refusing to change sealed table")
sys.stdout.write(s)
