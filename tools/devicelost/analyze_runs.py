#!/usr/bin/env python3
"""T1076: tabulate physical DeviceLost runs (t8-fatal.log + t8-telemetry.log).

Usage: python3 -I analyze_runs.py RUN_DIR [RUN_DIR ...]
A RUN_DIR holds t8-fatal.log and (optionally) t8-telemetry.log as collected from
/me1/runs/. Prints one line per run:
  fatal op/result, GPU channel info32, submit_total, last submit's graphics/compute
  hash, draws/dispatches, seconds from the newest vkAllocateMemory to the fatal,
  and how many submits had elapsed since the start of the last Bink movie
  (SAMPLER intervals with ~7 submits/frame and <5 ms GPU/frame), plus the
  largest-dispatch submits among the 64 kept rows (offset from the fatal).
Read-only. No dependencies.
"""
import os
import re
import sys


def kv(line):
    return dict(m.groups() for m in re.finditer(r'(\w+)=(\S+)', line))


def analyze(run):
    fatal = os.path.join(run, 't8-fatal.log')
    tele = os.path.join(run, 't8-telemetry.log')
    if not os.path.exists(fatal):
        return None
    rows, allocs, head, chan = [], [], {}, {}
    with open(fatal, errors='replace') as f:
        for line in f:
            if line.startswith('T33_FATAL'):
                head = kv(line)
            elif line.startswith('T33_SUBMIT'):
                rows.append(kv(line))
            elif line.startswith('T537_ALLOC'):
                allocs.append(kv(line))
            elif line.startswith('T661_CHANNEL'):
                chan = kv(line)
    if not head:
        return None
    total = int(head.get('submit_total', 0))
    out = {'run': os.path.basename(run.rstrip('/')),
           'op': '%s/%s' % (head.get('operation'), head.get('result')),
           'info32': chan.get('info32', '-'), 'total': total}
    if rows:
        r = rows[0]
        out['last'] = 'g=%s c=%s draws=%s disp=%s' % (
            r['graphics_hash'][:6], r['compute_hash'][-6:], r['draws'], r['dispatches'])
        fat_ms = int(r['tick_ms'])
        newest = [a for a in allocs if a.get('type') == '0' and a.get('size') == '67108864']
        if newest:
            out['dt_alloc_s'] = round((fat_ms - int(newest[0]['ns']) / 1e6) / 1000.0, 1)
        out['big'] = ' '.join('[-%d g=%s d=%s dr=%s]' % (
            total - int(x['seq']), x['graphics_hash'][:6], x['dispatches'], x['draws'])
            for x in rows if int(x['dispatches']) > 200)
    if os.path.exists(tele) and total:
        prev = None
        start = None
        in_movie = False
        with open(tele, errors='replace') as f:
            for line in f:
                if ' SAMPLER ' not in line:
                    continue
                d = kv(line)
                try:
                    t, fr, g = int(d['tick']), int(d['frames']), int(d['gpu_ns'])
                except (KeyError, ValueError):
                    continue
                if prev and fr > prev[1]:
                    spf = (t - prev[0]) / (fr - prev[1])
                    gpf = (g - prev[2]) / 1e6 / (fr - prev[1])
                    movie = gpf < 5 and 6.5 < spf < 7.6
                    if movie and not in_movie:
                        start = prev[0]
                    in_movie = movie
                prev = (t, fr, g)
        if in_movie and start is not None:
            out['movie_submits'] = total - start
    return out


def main():
    for run in sys.argv[1:]:
        r = analyze(run)
        if not r:
            print(run, 'no fatal data')
            continue
        print(' | '.join('%s=%s' % kv_ for kv_ in r.items()))


if __name__ == '__main__':
    main()
