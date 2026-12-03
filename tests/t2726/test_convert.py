"""SYNTHETIC fixtures only. No real Switch button sequence is asserted."""
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('converter', ROOT/'scripts/t2726/convert.py')
c = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c)


def fixture():
    identity = dict(capture_build='a'*32, base_sha256=c.BASE, guest_sha256=c.GUEST,
                    fixture_kind='SYNTHETIC_NOT_PHYSICAL')
    rows = [dict(format='T2717_CALIBRATION', version=2, prior_inputs=0, mode='CALIBRATION_NOT_MEASUREMENT', build='a'*32,
                 run='SYNTHETIC_NOT_A_CONSOLE_RUN', source_image_match=1, autobench_conflict=0),
            dict(clock_pair_monotonic_us=4000000, clock_pair_ticks_ns=9000000000,
                 clock_pair_valid=1),
            dict(marker=1, marker_ns=8999000000, input_complete=1, events=5,
                 dropped=0, memory_anchors_match=1)]
    for i, (us, buttons) in enumerate([(1000000,0), (1100000,0x4000),
                                      (1300000,0), (2000000,0xa010), (2100000,0)]):
        rows.append(dict(seq=i, us=us, buttons=buttons, axes=[128,128,128,128,0,0], connected=1))
    rows.insert(1, dict(origin_kind='BEFORE_GUEST_INPUT', origin_state='NO_INPUT_DELIVERED', origin_us=1000000, initial_us=1000000, input_clock='CLOCK_MONOTONIC_US', run=rows[0]['run'], build=rows[0]['build'], prior_inputs=0, clock_errors=0, initial_seq=0, initial_state=dict(buttons=0, axes=[128,128,128,128,0,0], connected=1)))
    rows.append(dict(typed_identity_valid=1, reason='typed_identity_only_not_scene_ready',
                     world=123, world_name='SYNTHETIC', world_type='World',
                     engine=456, engine_type='Engine', reads=100, bytes=1000, scene_ready=None))
    return rows, identity


def encode(rows):
    return ('\n'.join(json.dumps(r) for r in rows)+'\n').encode()


class ConvertTests(unittest.TestCase):
    def test_exact_sequence_and_repeatability(self):
        rows, identity = fixture()
        raw = encode(rows)
        cfg, receipt = c.convert(raw, identity)
        self.assertEqual((cfg, receipt), c.convert(raw, identity))
        self.assertIn('enabled=0\n', cfg)
        self.assertIn('press=100,200,1\n', cfg)  # effective Cross -> native A
        self.assertIn('press=1000,100,200a\n', cfg)  # Circle+Square+Up
        self.assertIsNone(receipt['scene_ready'])
        self.assertEqual(receipt['events'], rows[4:-1])
        self.assertEqual(receipt['mark_monotonic_ns'], 3999000000)

    def test_each_button_roundtrip(self):
        for orbis, native in c.MAP.items():
            rows, identity = fixture()
            rows[5]['buttons'] = orbis
            cfg, _ = c.convert(encode(rows), identity)
            self.assertIn(f'press=100,200,{native:x}\n', cfg)

    def test_origin_precedes_first_delivered_state(self):
        rows, identity = fixture()
        rows[1]['origin_us'] = 990000
        cfg, receipt = c.convert(encode(rows), identity)
        self.assertIn('press=110,200,1\n', cfg)
        self.assertEqual(receipt['origin']['initial_us'], 1000000)

    def test_rejections(self):
        mutations = {
            'overflow': lambda r,i: r[3].update(dropped=1),
            'incomplete': lambda r,i: r[3].update(input_complete=0),
            'missing_marker': lambda r,i: r[3].pop('marker'),
            'event_count': lambda r,i: r[3].update(events=6),
            'base': lambda r,i: i.update(base_sha256='0'*64),
            'guest': lambda r,i: i.update(guest_sha256='0'*64),
            'capture_build': lambda r,i: r[0].update(build='b'*32),
            'source': lambda r,i: r[0].update(source_image_match=0),
            'mode_conflict': lambda r,i: r[0].update(autobench_conflict=1),
            'legacy_version': lambda r,i: r[0].update(version=1),
            'origin_session': lambda r,i: r[1].update(run='OTHER'),
            'origin_build': lambda r,i: r[1].update(build='b'*32),
            'clock_error': lambda r,i: r[1].update(clock_errors=1),
            'initial_mismatch': lambda r,i: r[1].update(initial_us=999999),
            'origin_missing': lambda r,i: r[1].pop('origin_us'),
            'clock': lambda r,i: r[2].update(clock_pair_valid=0),
            'input_clock': lambda r,i: r[1].update(input_clock='UNKNOWN'),
            'anchors': lambda r,i: r[3].update(memory_anchors_match=0),
            'ready': lambda r,i: r[-1].update(scene_ready=True),
            'prior_input': lambda r,i: r[1].update(prior_inputs=1),
            'bad_origin': lambda r,i: r[1].update(origin_us=2000000),
            'bad_seq': lambda r,i: r[5].update(seq=20),
            'bad_time': lambda r,i: r[5].update(us=1000000),
            'after_mark': lambda r,i: r[8].update(us=5000000),
            'axes': lambda r,i: r[5].update(axes=[127,128,128,128,0,0]),
            'disconnect': lambda r,i: r[5].update(connected=0),
            'unsupported_chord': lambda r,i: r[5].update(buttons=0x600),
            'fractional_ms': lambda r,i: r[5].update(us=1100001),
            'short_pulse': lambda r,i: r[6].update(us=1110000),
            'missing_release': lambda r,i: r[8].update(buttons=0x4000),
            'initial_held': lambda r,i: r[4].update(buttons=0x4000),
        }
        for name, mutation in mutations.items():
            with self.subTest(name=name):
                rows, identity = fixture()
                mutation(rows, identity)
                with self.assertRaises((ValueError, KeyError)):
                    c.convert(encode(rows), identity)

    def test_truncations_and_extra_data(self):
        rows, identity = fixture()
        raw = encode(rows)
        for bad in [raw[:-1], raw[:-8], encode(rows[:-1]), raw+b'{}\n',
                    raw.replace(b'"seq": 0', b'"seq": 0, "seq": 0')]:
            with self.subTest(length=len(bad)), self.assertRaises(ValueError):
                c.convert(bad, identity)


if __name__ == '__main__':
    unittest.main()
