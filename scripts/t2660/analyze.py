"""Verify T2657 R3 collection and summarize available measurements; no console I/O."""
import hashlib
import json
import re
from pathlib import Path
import sys

root = Path(sys.argv[1])
manifest = json.loads((root / 'out/t2657/collection/r3/manifest.sha256.json').read_text())
files = []
for entry in manifest['files']:
    path = root / entry['local'].replace('\\', '/')
    data = path.read_bytes()
    assert entry['verified'] and entry['complete']
    assert len(data) == entry['bytes']
    assert hashlib.sha256(data).hexdigest() == entry['sha256']
    files.append(path)
counts = {key: 0 for key in ('R3_COUNTERS ', 'R3_OBJECT ')}
samples = []
for path in files:
    if path.suffix not in ('.log', '.partial'):
        continue
    for line in path.read_text(errors='replace').splitlines():
        for key in counts:
            counts[key] += key in line
        if 'SAMPLER seq=' in line:
            samples.append(dict(re.findall(r'(\w+)=([^ ]+)', line)))
keys = ('frames', 'F_ns', 'R_ns', 'cp_ms', 'game_ms', 'cpu_cp_ms', 'submits',
        'invalidations', 'gen_skips', 'clk_cpu_mhz', 'clk_gpu_mhz', 'clk_emc_mhz')
summary = {key: {'first': samples[0].get(key), 'last': samples[-1].get(key),
                'unique': sorted({s.get(key, '') for s in samples})[:20]}
           for key in keys} if samples else {}
windows = []
for first, last in ((2, 6), (13, 15), (18, 22), (1, 22)):
    a, b = samples[first - 1], samples[last - 1]
    frames = int(b['frames']) - int(a['frames'])
    wall = int(b['F_ns']) - int(a['F_ns'])
    cp = int(b['R_ns']) - int(a['R_ns'])
    windows.append(dict(first_sampler=first, last_sampler=last, frames=frames,
                        frame_interval_s=wall / 1e9,
                        fps=frames * 1e9 / wall if wall else None,
                        profile_R_ms_per_frame=cp / frames / 1e6 if frames else None))
print(json.dumps(dict(verified_files=len(files), markers=counts,
                     sampler_rows=len(samples), fields=summary, windows=windows,
                     limits='Absent R3 markers mean unavailable, never zero cost or zero plans. '
                     'No equivalent-control gain, cache hit rate or per-object cost inferred.'), indent=2))
