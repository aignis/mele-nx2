#!/usr/bin/env python3
"""Generate deterministic E3-v1/E2 fixtures and exercise strict accounting replay."""
import hashlib
import json
from pathlib import Path
import struct
import sys
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import read_gc_trace as envelope
import replay_gc_trace as model

KIND = 0x5b01  # TEST ONLY: E3 has not assigned production envelope kinds.
OUT = Path(sys.argv.pop(1)).resolve() if len(sys.argv) > 1 else Path('/tmp/gc-replay-v1-tests')
OUT.mkdir(parents=True, exist_ok=True)
EVIDENCE = {}


def events():
    return [
        (0, 0, (101, 202, 303)),
        (1, 1, (11, 0x100000, 65536, 0, 0, 0)),
        (1, 1, (12, 0x110000, 65536, 0, 0, 0)),
        (1, 1, (13, 0x200000, 65536, 0, 0, 0)),
        (1, 1, (14, 0x300000, 131072, 0, 1, 0)),
        (3, 1, (11, 0x400000, 4096, 0, 0, 0)),
        (5, 1, (11, 0)), (5, 1, (11, 1)), (11, 1, (13,)),
        (1, 100, (15, 0x200000, 131072, 0, 0, 0)),
        (6, 100, (15, 13, 0x200000, 131072)), (2, 100, (13,)),
        (7, 200, (11, 1, 0, 65536)),
        (7, 200, (15, 0, 8, 131072)), (7, 200, (14, 0, 1, 131072)),
        (10, 200, (4, 1, 5)), (2, 200, (11,)),
        (7, 400, (12, 1, 0, 65536)),
        (7, 400, (15, 0, 8, 131072)), (7, 400, (14, 0, 1, 131072)),
        (10, 400, (3, 1, 4)), (2, 400, (12,)), (4, 400, (11,)),
        (12, 400, (24, 0)),
    ]


def encode(items):
    header = model.HEADER.pack(model.MAGIC, 1, 32, 32, 0, 0, 0)
    records = []
    for seq, (kind, tick, fields) in enumerate(items, 1):
        payload = struct.pack('<' + model.LAYOUTS[kind], *fields).ljust(24, b'\0')
        records.append(model.EVENT.pack(kind, seq % 65536, tick, payload))
    return header, records


def frame(kind, seq, submit, payload):
    raw = envelope.RECORD.pack(0x35425254, 1, 48, kind, len(payload), seq, submit, 1000, 0, 0)
    crc = zlib.crc32(payload, zlib.crc32(raw[:40]))
    return raw[:40] + struct.pack('<I', crc) + raw[44:] + payload


def container(header, records, ticket_gap=False, reorder_tickets=False, status_change=None):
    raw = envelope.FILE.pack(b'LIFT5B01', 1, 128, b'0' * 32, b'1' * 32,
                             1000, 64 * 1024 * 1024, 4096, 256, bytes(20), 0)
    raw = raw[:124] + struct.pack('<I', zlib.crc32(raw[:124]))
    payloads = [header] + records
    for ticket, payload in enumerate(payloads, 1):
        seq = ticket
        if ticket_gap and ticket == len(payloads):
            seq += 1
        if reorder_tickets and ticket in (1, 2):
            seq = 3 - ticket
        submit = 0 if ticket == 1 else model.EVENT.unpack(payload)[2]
        raw += frame(KIND, seq, submit, payload)
    count = len(payloads)
    status = dict.fromkeys(envelope.STATUS_NAMES, 0)
    status.update(attempted=count, accepted=count, written=count,
                  bytes_accepted=count * 80, bytes_written=count * 80, flushes=1, final=1)
    if status_change:
        status.update(status_change)
    raw += frame(envelope.STATUS_KIND, 0, 0,
                 struct.pack('<16Q', *(status[name] for name in envelope.STATUS_NAMES)))
    return raw


class ReplayTests(unittest.TestCase):
    def fixture(self, name, items=None, records=None, header=None, **kwargs):
        default_header, default_records = encode(events() if items is None else items)
        data = container(default_header if header is None else header,
                         default_records if records is None else records, **kwargs)
        path = OUT / (name + '.bin')
        path.write_bytes(data)
        return path

    def rejected(self, name, match, **kwargs):
        path = self.fixture(name, **kwargs)
        # Confirm semantic negative controls have VALID E2 CRC/framing/footer.
        list(envelope.iter_trace(path))
        with self.assertRaisesRegex(model.ReplayError, match) as caught:
            model.replay(path, KIND)
        EVIDENCE[name] = {'result': 'EXPECTED_REJECTION', 'message': str(caught.exception),
                          'e2_transport_valid': True}

    def test_roundtrip(self):
        path = self.fixture('valid')
        result = model.replay(path, KIND)
        gc = result['sessions'][0]['gc']
        self.assertEqual([(g['tick'], g['recorded_victim_ids'], g['destroyed_victim_ids'],
                           g['recorded_bytes'], g['destroyed_bytes']) for g in gc],
                         [(200, [11], [11], 65536, 65536), (400, [12], [12], 65536, 65536)])
        self.assertEqual([g['omitted_bytes'] for g in gc], [262144, 262144])
        self.assertEqual(result['sessions'][0]['logical_live_bytes'], 262144)
        self.assertEqual(result['sessions'][0]['logical_peak_bytes'], 462848)
        self.assertFalse(result['policy_replay_ready'])
        self.assertFalse(result['calibrated'])
        (OUT / 'valid-results.json').write_text(json.dumps(result, indent=2) + '\n')
        EVIDENCE['roundtrip'] = {'result': 'PASS', 'gc': gc}

    def test_victim_changed_same_bytes(self):
        items = events()
        items[12] = (7, 200, (12, 1, 0, 65536))  # 11 -> 12, same live size and bytes.
        self.rejected('wrong-victim-same-bytes', 'victim mismatch', items=items)

    def test_consistent_substitution_is_not_selection_proof(self):
        items = events()
        for index, resource_id in ((12, 12), (16, 12), (17, 11), (21, 11)):
            kind, tick, values = items[index]
            items[index] = (kind, tick, (resource_id,) + values[1:])
        result = model.replay(self.fixture('consistent-substitution', items=items), KIND)
        self.assertFalse(result['policy_replay_ready'])
        EVIDENCE['policy-limit-control'] = {'result': 'PASS_ACCOUNTING_ONLY',
            'message': 'Both decisions and lifecycle swapped consistently; v1 cannot prove selector choice.'}

    def test_inner_sequence_gap(self):
        header, records = encode(events())
        raw = records[12]
        records[12] = raw[:2] + struct.pack('<H', 14) + raw[4:]
        self.rejected('inner-sequence-gap', '5b sequence gap', records=records)

    def test_transport_sequence_gap(self):
        self.rejected('transport-sequence-gap', 'E2 event sequence gap', ticket_gap=True)

    def test_transport_reordered_tickets(self):
        result = model.replay(self.fixture('reordered-tickets', reorder_tickets=True), KIND)
        self.assertEqual(len(result['sessions'][0]['gc']), 2)

    def test_missing_end(self):
        self.rejected('missing-end', 'missing END', items=events()[:-1])

    def test_end_count(self):
        items = events()
        items[-1] = (12, 400, (23, 0))
        self.rejected('wrong-end-count', 'END count/loss mismatch', items=items)

    def test_end_loss(self):
        items = events()
        items[-1] = (12, 400, (24, 1))
        self.rejected('end-loss', 'END count/loss mismatch', items=items)

    def test_header_loss(self):
        header = model.HEADER.pack(model.MAGIC, 1, 32, 32, 0, 1, 0)
        self.rejected('header-loss', 'loss_counter', header=header)

    def test_dma_inherited(self):
        items = events()
        items[13] = (7, 200, (15, 1, 0, 131072))
        self.rejected('dma-inherited-eviction', 'persistent DMA', items=items)

    def test_omission_reason(self):
        items = events()
        items[14] = (7, 200, (14, 0, 0, 131072))
        self.rejected('omit-without-reason', 'clean-only rule', items=items)

    def test_wrong_bytes(self):
        items = events()
        items[12] = (7, 200, (11, 1, 0, 65535))
        self.rejected('wrong-victim-bytes', 'GC_DECISION/bytes', items=items)

    def test_loss_status(self):
        self.rejected('transport-loss', 'non-lossless terminal',
                      status_change={'attempted': 26, 'dropped_busy': 1})

    def test_terminal_count(self):
        self.rejected('wrong-terminal-count', 'sequence gap/count', status_change={'written': 1})

    def test_terminal_bytes(self):
        self.rejected('wrong-terminal-bytes', 'terminal byte count', status_change={'bytes_written': 1})

    def test_raw(self):
        header, records = encode(events())
        path = OUT / 'valid-raw-v1.bin'
        path.write_bytes(header + b''.join(records))
        result = model.replay(path)
        self.assertEqual(result['sessions'][0]['record_count'], 24)

    def test_sequence_wrap(self):
        items = events()[:2] + [(5, 1, (11, 0))] * 65535
        items.append((12, 1, (len(items) + 1, 0)))
        header, records = encode(items)
        path = OUT / 'seq-wrap-raw.bin'
        path.write_bytes(header + b''.join(records))
        self.assertEqual(model.replay(path)['sessions'][0]['record_count'], 65538)

    def test_truncated_inner_record(self):
        header, records = encode(events())
        path = OUT / 'truncated-inner.bin'
        path.write_bytes(header + b''.join(records)[:-1])
        with self.assertRaisesRegex(model.ReplayError, 'truncated 5b event'):
            model.replay(path)

    def test_crc(self):
        path = self.fixture('bad-crc')
        raw = bytearray(path.read_bytes())
        raw[180] ^= 1
        path.write_bytes(raw)
        with self.assertRaisesRegex(envelope.TraceError, 'CRC mismatch'):
            model.replay(path, KIND)

    def test_missing_footer(self):
        path = self.fixture('missing-footer')
        path.write_bytes(path.read_bytes()[:-176])
        with self.assertRaisesRegex(envelope.TraceError, 'no terminal status'):
            model.replay(path, KIND)

    def test_truncated_payload(self):
        path = self.fixture('truncated-envelope')
        path.write_bytes(path.read_bytes()[:-1])
        with self.assertRaisesRegex(envelope.TraceError, 'truncated payload'):
            model.replay(path, KIND)

    def test_multiple_sessions(self):
        path = self.fixture('multi-session')
        path.write_bytes(path.read_bytes() * 2)
        self.assertEqual(len(model.replay(path, KIND)['sessions']), 2)

    def test_unknown_binding(self):
        path = self.fixture('binding-not-inferred')
        with self.assertRaisesRegex(model.ReplayError, 'invalid 5b magic'):
            model.replay(path)  # Never guess how E2 kinds map to E3.
        with self.assertRaisesRegex(model.ReplayError, 'TEST record binding'):
            model.replay(path, KIND + 1)

    def test_oom_not_calibrated(self):
        items = events()
        items[-1:-1] = [(8, 400, (1048576, 0)), (9, 400, (0, 8388608, 7340032, 9))]
        items[-1] = (12, 400, (len(items), 0))
        result = model.replay(self.fixture('oom-not-calibrated', items=items), KIND)
        self.assertFalse(result['sessions'][0]['oom'][0]['physical_oom_peak_verified'])


if __name__ == '__main__':
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ReplayTests))
    hashes = {str(p.relative_to(OUT)): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(OUT.glob('*.bin'))}
    report = {'tests': result.testsRun, 'failures': len(result.failures),
              'errors': len(result.errors), 'successful': result.wasSuccessful(),
              'evidence': EVIDENCE, 'fixture_sha256': hashes}
    (OUT / 'test-results.json').write_text(json.dumps(report, indent=2) + '\n')
    sys.exit(0 if result.wasSuccessful() else 1)
