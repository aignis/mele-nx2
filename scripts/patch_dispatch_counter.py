#!/usr/bin/env python3
"""Upgrade the sealed generated table's slow-path counter without changing its entries."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
from gen_dispatch_table import instrument_row_cache
s = sys.stdin.read()
old = """    recomp_lookup_calls++;
    if (recomp_sample_enabled && (recomp_lookup_calls & 0xFFFFul) == 0)
        recomp_note_target(rip, recomp_lookup_calls);"""
new = """    unsigned long calls = __atomic_add_fetch(&recomp_lookup_calls, 1, __ATOMIC_RELAXED);
    if (__atomic_load_n(&recomp_sample_enabled, __ATOMIC_RELAXED) && (calls & 0xFFFFul) == 0)
        recomp_note_target(rip, calls);"""
if s.count(old) == 1:
    s = s.replace(old, new)
elif s.count(new) != 1:
    raise SystemExit("unrecognized dispatch counter; refusing to change sealed table")
sys.stdout.write(instrument_row_cache(s))
