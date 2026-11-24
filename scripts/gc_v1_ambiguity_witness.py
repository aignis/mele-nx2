#!/usr/bin/env python3
"""Exhibit a first v1 selector ambiguity without consuming recorded victims.

This is a directed witness for the documented AGE rule, not the production GC
selector. Both buffers are clean; invocation/configuration are held fixed. Only
unrecorded repeated touches differ. Fixture uses the explicitly provisional packed
raw-v1 encoding from the initial E1 delivery, not a newly assigned E2 binding.
"""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import replay_gc_trace as decoder


def age_rule_witness(states, policy):
    # No trace, GC_DECISION, expected ID or expected byte parameter is accepted.
    cutoff = policy['gc_tick'] - min(policy['age_limit'], policy['gc_tick'])
    victims = []
    for state in sorted(states, key=lambda item: item['lru_tick']):
        if state['lru_tick'] > cutoff:
            break
        if len(victims) == policy['max_deletions']:
            break
        victims.append(state['id'])
    return victims


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    events = [
        (0, 0, (101, 202, 303)),
        (1, 1, (11, 0x100000, 65536, 0, 0, 0)),
        (1, 1, (12, 0x110000, 65536, 0, 0, 0)),
        (5, 1, (11, 0)),
        (5, 1, (12, 0)),
        (7, 200, (11, 1, 0, 65536)),  # Oracle ONLY, never passed to selection.
        (2, 200, (11,)),
        (12, 200, (8, 0)),
    ]
    header = decoder.HEADER.pack(decoder.MAGIC, 1, 32, 32, 0, 0, 0)
    records = [decoder.EVENT.pack(kind, seq, tick,
               struct.pack('<' + decoder.LAYOUTS[kind], *values).ljust(24, b'\0'))
               for seq, (kind, tick, values) in enumerate(events, 1)]
    trace = header + b''.join(records)
    fixture = args.output / 'same-trace-two-states.bin'
    fixture.write_bytes(trace)
    prefix = header + b''.join(records[:5])
    expected_only = decoder.replay(fixture)['sessions'][0]['gc'][0]['recorded_victim_ids']
    assert expected_only == [11]
    policy = {'gc_tick': 200, 'age_limit': 160, 'max_deletions': 32,
              'invocation': 'held fixed: normal GC entered',
              'eligibility': 'held fixed: both buffers fully clean',
              'scan_limit': 512}
    worlds = []
    for label, touched_id in (('A', 12), ('B', 11)):
        states = [{'id': resource_id, 'size': 65536,
                   'lru_tick': 190 if resource_id == touched_id else 1}
                  for resource_id in (11, 12)]
        victims = age_rule_witness(states, policy)
        worlds.append({'world': label, 'pre_state': states,
                       'unrecorded_event': {'kind': 'repeated use/LRU touch',
                                            'id': touched_id, 'tick': 190,
                                            'why_absent': 'FIRST_USE already emitted at tick 1'},
                       'computed_victims': victims,
                       'computed_bytes': sum(s['size'] for s in states if s['id'] in victims),
                       'same_observed_prefix_sha256': hashlib.sha256(prefix).hexdigest(),
                       'matches_recorded_oracle': victims == expected_only})
    assert worlds[0]['computed_victims'] == [11]
    assert worlds[1]['computed_victims'] == [12]
    assert worlds[0]['computed_bytes'] == worlds[1]['computed_bytes'] == 65536
    assert worlds[0]['same_observed_prefix_sha256'] == worlds[1]['same_observed_prefix_sha256']
    # Alter ONLY the oracle and its matching destruction. The independent rule's
    # inputs and predictions must remain byte-identical in both worlds.
    alternate = list(records)
    alternate[5] = decoder.EVENT.pack(7, 6, 200, struct.pack('<IBBI', 12, 1, 0, 65536).ljust(24, b'\0'))
    alternate[6] = decoder.EVENT.pack(2, 7, 200, struct.pack('<I', 12).ljust(24, b'\0'))
    altered = args.output / 'oracle-only-changed.bin'
    altered.write_bytes(header + b''.join(alternate))
    assert decoder.replay(altered)['sessions'][0]['gc'][0]['recorded_victim_ids'] == [12]
    for world in worlds:
        assert age_rule_witness(world['pre_state'], policy) == world['computed_victims']
    result = {'result': 'AMBIGUOUS_V1_INPUTS', 'policy_replay_ready': False,
              'first_ambiguous_decision': {'event_index_1_based': 6, 'seq': 6, 'tick': 200,
                                            'type': 'GC_DECISION', 'recorded_oracle_ids': expected_only},
              'unchanged_full_trace_sha256': hashlib.sha256(trace).hexdigest(),
              'policy_held_fixed': policy, 'worlds': worlds,
              'missing_event_field': 'LRU_UPDATE or snapshot before GC: id, lru_tick and LRU order on repeated use',
              'oracle_independence_control': 'PASS: swapping only recorded victims/destructions leaves predictions unchanged',
              'qualification': 'Directed age-rule witness, not production selector or console calibration'}
    (args.output / 'results.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
