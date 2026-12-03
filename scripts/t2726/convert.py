"""Strict T2717 JSONL -> disabled T2712 config. No readiness inference.

Identity JSON from the composition receipt supplies capture_build, base_sha256
and guest_sha256. Format v2 records its origin/initial state explicitly, in the
same session and serialized-input clock. Legacy v1 has no usable origin.
The origin is captured before guest input starts; replay init/poll must use
the same CLOCK_MONOTONIC domain and startup boundary as specified in E2 recipe.
"""
import argparse
import hashlib
import json
from pathlib import Path

BASE = 'ff2f8ba03a4479ff0c3225459e44b4db407a33d4c30f4468d56332b111ee1632'
GUEST = 'f0ebd7260812d4a0e9eab4b81b6c76ba2743bd320ee1803ff2f3b7f90aa6563a'
# runtime_lift nro_pad_sampler swaps native A/B BEFORE me1_pad_sample_from_hid.
MAP = {0x4000: 1, 0x2000: 2, 0x1000: 4, 0x8000: 8,
       0x80: 0x1000, 0x10: 0x2000, 0x20: 0x4000, 0x40: 0x8000}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(value, low=0, high=(1 << 64)-1):
    require(type(value) is int and low <= value <= high, 'invalid integer')
    return value


def unique(pairs):
    out = {}
    for key, value in pairs:
        require(key not in out, 'duplicate JSON key')
        out[key] = value
    return out


def convert(raw, identity):
    require(identity['base_sha256'] == BASE and identity['guest_sha256'] == GUEST,
            'incompatible base/guest identity')
    build = identity['capture_build']
    require(isinstance(build, str) and len(build) == 32 and
            all(c in '0123456789abcdef' for c in build), 'invalid capture build')
    require(raw.endswith(b'\n') and len(raw) < 262144, 'truncated/oversized JSONL')
    rows = [json.loads(line, object_pairs_hook=unique) for line in raw.splitlines()]
    require(len(rows) >= 6 and all(type(r) is dict for r in rows), 'truncated record')
    head, start, clock, mark, *tail = rows
    require(head.get('format') == 'T2717_CALIBRATION' and head.get('version') == 2,
            'unsupported capture version (v1 has no explicit origin)')
    require(head.get('mode') == 'CALIBRATION_NOT_MEASUREMENT' and
            head.get('build') == build and head.get('source_image_match') == 1 and
            head.get('autobench_conflict') == 0 and head.get('prior_inputs') == 0 and
            bool(head.get('run')), 'invalid capture identity/mode/prior input')
    require(start.get('origin_kind') == 'BEFORE_GUEST_INPUT' and
            start.get('origin_state') == 'NO_INPUT_DELIVERED' and
            start.get('input_clock') == 'CLOCK_MONOTONIC_US' and
            start.get('run') == head['run'] and start.get('build') == build and
            start.get('initial_seq') == 0 and start.get('prior_inputs') == 0 and
            start.get('clock_errors') == 0, 'invalid origin/session/clock or uncaptured prior input')
    origin = integer(start['origin_us'])
    require(start.get('initial_state') == dict(buttons=0, axes=[128,128,128,128,0,0], connected=1),
            'origin must be a captured initial neutral connected state')
    require(clock.get('clock_pair_valid') == 1, 'missing clock bridge')
    mono = integer(clock['clock_pair_monotonic_us'])
    ticks = integer(clock['clock_pair_ticks_ns'])
    require(mark.get('marker') == 1 and mark.get('input_complete') == 1 and
            mark.get('dropped') == 0 and mark.get('memory_anchors_match') == 1,
            'missing mark, overflow or incomplete capture')
    n = integer(mark['events'], 1, 128)
    require(len(tail) == n + 1, 'event count mismatch/truncated record')
    events, witness = tail[:-1], tail[-1]
    require(events[0].get('us') == integer(start['initial_us']) and
            all(events[0].get(k) == v for k,v in start['initial_state'].items()),
            'initial state does not match first delivered event')
    require('scene_ready' in witness and witness['scene_ready'] is None and
            'typed_identity_valid' in witness and 'reason' in witness,
            'missing terminal witness or unexpected readiness')
    mark_ns = integer(mark['marker_ns'])
    require(mark_ns <= ticks, 'mark after clock bridge')
    # Preserve nanosecond remainder: never round the clock conversion.
    mark_mono_ns = mono * 1000 + mark_ns - ticks
    previous = -1
    segments = []
    translated = []
    for i, e in enumerate(events):
        require(e.get('seq') == i, 'noncontiguous event sequence')
        us = integer(e['us'])
        require(us >= origin and us > previous and us*1000 <= mark_mono_ns,
                'unordered input or incompatible time origin/mark')
        previous = us
        require(e.get('connected') == 1 and e.get('axes') == [128,128,128,128,0,0],
                'axes/disconnection not representable by T2712')
        buttons = integer(e['buttons'], 0, (1 << 32)-1)
        require(buttons & ~sum(MAP) == 0, 'unsupported effective buttons')
        hid = sum(v for k, v in MAP.items() if buttons & k)
        translated.append((us, hid))
    require(translated[0][1] == 0 and translated[-1][1] == 0,
            'initial neutral and explicit final release required')
    for (us, hid), (end, _) in zip(translated, translated[1:]):
        if not hid:
            continue
        require((us-origin) % 1000 == 0 and (end-us) % 1000 == 0,
                'sub-millisecond input cannot be preserved')
        at, duration = (us-origin)//1000, (end-us)//1000
        require(32 <= duration <= 10000 and at+duration <= 600000,
                'pulse outside T2712 limits')
        segments.append((at, duration, hid))
    require(0 < len(segments) <= 32, 'T2712 pulse count outside limits')
    settle = 5000
    timeout = max(180000, segments[-1][0]+segments[-1][1]+settle+1)
    require(timeout <= 600000, 'T2712 timeout outside limits')
    cfg = ('# T2726 converted capture; NOT scene/save readiness\n'
           '# Review identity and origin receipt before any physical application\n'
           'enabled=0\n' + f'timeout_ms={timeout}\nsettle_ms={settle}\n' +
           ''.join(f'press={a},{b},{c:x}\n' for a,b,c in segments))
    receipt = dict(task='T2726', capture_sha256=hashlib.sha256(raw).hexdigest(),
                   identity=identity, run=head['run'], events=events,
                   origin=start, clock_bridge=clock, marker=mark, witness=witness,
                   mark_monotonic_ns=mark_mono_ns, sequence=segments,
                   scene_ready=None, enabled=False,
                   status='CONVERTED_DISABLED_NOT_PHYSICAL_VALIDATION',
                   limits='T2712 ms precision; scheduler uses CLOCK_MONOTONIC and same pre-guest init boundary; native A/B swap inverted; no marker timing or readiness hook installed')
    receipt['config_sha256'] = hashlib.sha256(cfg.encode()).hexdigest()
    return cfg, receipt


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--capture', type=Path, required=True)
    p.add_argument('--identity', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    a = p.parse_args()
    try:
        identity_raw = a.identity.read_bytes()
        cfg, receipt = convert(a.capture.read_bytes(), json.loads(identity_raw, object_pairs_hook=unique))
        receipt['identity_file_sha256'] = hashlib.sha256(identity_raw).hexdigest()
    except (ValueError, KeyError, TypeError, OSError) as e:
        p.exit(2, f'REJECTED: {e}\n')
    # All validation precedes output creation. Never replace a prior conversion.
    a.output_dir.mkdir(parents=True, exist_ok=False)
    (a.output_dir/'autobench.cfg').write_bytes(cfg.encode())
    (a.output_dir/'receipt.json').write_text(json.dumps(receipt, indent=2)+'\n', encoding='utf-8')
    print('CONVERTED_DISABLED_NOT_PHYSICAL_VALIDATION', a.output_dir)


if __name__ == '__main__':
    main()
