#!/usr/bin/env python3
"""Resolve Top 20 functions by self CPU time and us/draw from r0-replay-prof.fn_profile.json."""
import argparse
import json
import subprocess
from pathlib import Path

ADDR2LINE = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-addr2line'
NM = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'


def elf_main_addr(elf: Path) -> int:
    out = subprocess.check_output([NM, '-n', str(elf)], text=True)
    for line in out.splitlines():
        parts = line.split()
        if len(parts) >= 3 and parts[2] == 'main':
            return int(parts[0], 16)
    return 0


def resolve_addrs(elf: Path, addrs: list[int]) -> list[tuple[str, str]]:
    if not addrs:
        return []
    hex_addrs = [f'0x{a:x}' for a in addrs]
    out = subprocess.check_output([ADDR2LINE, '-f', '-C', '-e', str(elf), *hex_addrs], text=True)
    lines = out.splitlines()
    return [(lines[i], lines[i + 1]) for i in range(0, len(lines) - 1, 2)]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--fn-profile', type=Path, required=True)
    ap.add_argument('--elf', type=Path, required=True)
    ap.add_argument('--meta', type=Path)
    ap.add_argument('--draws', type=int, default=0)
    ap.add_argument('--top', type=int, default=20)
    ap.add_argument('--out', type=Path)
    a = ap.parse_args()

    prof = json.loads(a.fn_profile.read_text(encoding='utf-8'))
    meta = json.loads(a.meta.read_text(encoding='utf-8')) if a.meta else {}
    total_draws = a.draws or int(meta.get('total_draws', 0))
    freq_hz = int(prof.get('clock', {}).get('frequency_hz', 19200000)) or 19200000

    slide = 0
    if meta.get('main_addr'):
        runtime_main = int(meta['main_addr'], 16)
        elf_main = elf_main_addr(a.elf)
        if runtime_main and elf_main:
            slide = runtime_main - elf_main

    rows = sorted(
        prof.get('functions', []),
        key=lambda r: (r['self']['cpu_ticks'], r['self']['wall_ns']),
        reverse=True,
    )[:a.top]

    resolved = resolve_addrs(a.elf, [int(r['addr'], 16) - slide for r in rows])
    top_list = []
    for idx, (row, (func, loc)) in enumerate(zip(rows, resolved), start=1):
        ticks = int(row['self']['cpu_ticks'])
        wall_ns = int(row['self']['wall_ns'])
        us_cpu = (ticks * 1e6) / freq_hz
        us_wall = wall_ns / 1000.0
        upd_cpu = (us_cpu / total_draws) if total_draws else 0.0
        upd_wall = (us_wall / total_draws) if total_draws else 0.0
        item = {
            'rank': idx,
            'addr': row['addr'],
            'elf_addr': f"0x{int(row['addr'], 16) - slide:x}",
            'function': func,
            'location': loc,
            'calls': int(row['calls']),
            'self_cpu_ticks': ticks,
            'self_cpu_us': round(us_cpu, 3),
            'self_wall_ns': wall_ns,
            'us_per_draw_cpu': round(upd_cpu, 4),
            'us_per_draw_wall': round(upd_wall, 4),
        }
        top_list.append(item)
        print(f"#{idx:2d} {upd_cpu:8.4f} us/draw ({us_cpu:10.1f} us, {row['calls']:8d} calls) {func} [{loc}]")

    result = {
        'total_draws': total_draws,
        'frequency_hz': freq_hz,
        'slide': f'0x{slide:x}',
        'complete': prof.get('complete', False),
        'top': top_list,
    }
    if a.out:
        a.out.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')


if __name__ == '__main__':
    main()
