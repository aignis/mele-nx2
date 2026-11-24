"""Compare gate2 (591a7b98) vs wake gate (348aa34a): flips over time, milestones, gaps."""
import re, sys
def scan(path):
    t = 0.0; f = 0; ft = []; marks = {}; last_ft = 0.0; gaps = []
    for l in open(path, errors='replace'):
        m = re.match(r'WG_FLIP phase=complete .*elapsed_s=([\d.]+) flip=(\d+)', l)
        if m:
            nt = float(m.group(1)); f = int(m.group(2))
            if last_ft: gaps.append((nt - last_ft, last_ft, f))
            last_ft = nt; t = nt; ft.append((nt, f)); continue
        m = re.match(r'WG_PROGRESS elapsed_s=([\d.]+)', l)
        if m: t = float(m.group(1)); continue
        for k in ('PAD_PERIODIC', 'IME_NAME opened', 'endstatus', 'music_bank.isb', 'CharacterCreation', 'ERROR', 'VIOLATION', 'abort'):
            if k in l and k not in marks: marks[k] = (round(t, 1), f)
    return ft, marks, sorted(gaps, reverse=True)[:5]
for p in sys.argv[1:]:
    ft, marks, gaps = scan(p)
    print('==', p)
    for T in (60, 120, 300, 600, 780, 900, 1000, 1100, 1137, 1184, 1200):
        n = max([f for t, f in ft if t <= T] or [0]); print(f'  t<={T}: flips={n}')
    print('  marks', marks)
    print('  top gaps (s, at, flip)', [(round(g, 2), round(a, 1), f) for g, a, f in gaps])
