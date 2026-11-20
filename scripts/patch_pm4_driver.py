#!/usr/bin/env python3
"""Propagate PM4 queue failures through the generated platform GNM driver."""
import sys

source = sys.stdin.read().replace('\r\n', '\n')

def change(old, new, expected=1):
    global source
    count = source.count(old)
    if count != expected:
        raise SystemExit(f'Unexpected GNM driver layout: {old!r} occurs {count}, expected {expected}')
    source = source.replace(old, new)

change('static void submit(', 'static int submit(')
change('if (ca && cs) lift_pm4_enqueue(ca, cs / 4);',
       'if (ca && cs && lift_pm4_enqueue(ca, cs / 4) != 0) return -1;')
change('if (da && ds) lift_pm4_enqueue(da, ds / 4);',
       'if (da && ds && lift_pm4_enqueue(da, ds / 4) != 0) return -1;')
change('    }\n}\n\nstatic uint64_t gstr_len',
       '    }\n    return 0;\n}\n\nstatic uint64_t gstr_len')
change('if (wl) submit((uint32_t)rsi, rdx, rcx, r8, r9);',
       'if (wl) r = submit((uint32_t)rsi, rdx, rcx, r8, r9);', 2)
change('else submit((uint32_t)rdi, rsi, rdx, rcx, r8);',
       'else r = submit((uint32_t)rdi, rsi, rdx, rcx, r8);', 2)
change('        me1_gnm_flips++;', '        if (!r) me1_gnm_flips++;')
sys.stdout.write(source)
