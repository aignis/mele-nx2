"""Directed reader -> consumer tests using persistent T2736 controlled fixtures."""
from pathlib import Path
import argparse
import hashlib
import json
import struct
import consume as adapter


def rewrite(data, drop=None, empty=None):
    """Repair wire hashes/footer to exercise semantic, not just CRC rejection."""
    out = bytearray(data[:128]); pos = 128; seq = 0
    while pos < len(data):
        h = bytearray(data[pos:pos+160]); n = struct.unpack_from('<Q', h, 112)[0]
        payload = data[pos+160:pos+160+n]; pos += 160+n
        kind = struct.unpack_from('<I', h)[0]
        if kind == drop:
            continue
        seq += 1; struct.pack_into('<Q', h, 8, seq)
        if kind == 14:
            payload = bytearray(payload)
            struct.pack_into('<2Q', payload, 8, seq-1, seq-1)
            payload[96:128] = hashlib.sha256(out).digest()
        if kind == empty:
            payload = b''
            struct.pack_into('<Q', h, 104, 0)  # event total
            struct.pack_into('<Q', h, 112, 0)  # fragment size
        h[128:160] = hashlib.sha256(payload).digest()
        out += h + payload
    return out


def run(repo, fixtures, output):
    output.mkdir(parents=True, exist_ok=True); rows = []
    for mode in ('plain', 'asan-ubsan'):
        cap = fixtures / (mode + '-normal.partial'); sink = adapter.Journal()
        receipt = adapter.consume(cap, sink, repo)
        records = sink.records
        assert [e['seq'] for e in records] == sorted(e['seq'] for e in records)
        sends = [e for e in records if e['kind'] == 'SEND' and e['route'] == 1]
        value = lambda e: int.from_bytes(bytes.fromhex(e['observed_bytes_hex'])[4:8], 'little')
        assert list(map(value, sends)) == [0x1111, 0x2222]
        packets = [e for e in records if e['kind'] == 'PACKET']
        ib = [e for e in packets if e['route'] == 0 and len(e['stream_version']['path']) == 2]
        ce = [e for e in packets if e['route'] == 1 and len(e['stream_version']['path']) == 2]
        assert list(map(value, ib)) == [0xaaaa, 0xbbbb]
        assert list(map(value, ce)) == [0x3333, 0x4444]
        assert [e['binding']['ticket'] for e in ib] == [1, 2]
        root_packets = [e for e in packets if e['route'] == 1 and e['stream_version']['root']]
        assert [e['stream_version']['root']['send_version'] for e in root_packets] == [
            sends[0]['seq'], sends[0]['seq'], sends[1]['seq'], sends[1]['seq']]
        cpu = [e for e in records if e['kind'] == 'CPU_WRITE']
        gpu = [e for e in records if e['kind'] == 'GPU_RECORD']
        assert [int(e['observed_bytes_hex'], 16) for e in cpu] == [0xaaaa0000, 0xbbbb0000]
        assert [struct.unpack('<4Q', bytes.fromhex(e['observed_bytes_hex']))[2] for e in gpu] == [0xaaaa, 0xbbbb]
        assert all(e['effective_packet_version'] < e['seq'] for e in cpu + gpu)
        assert all(e['stream_version']['root'] is None for e in ib + ce)
        # Consumer sees no descendant bytes at SEND/EDGE/STREAM. Same address
        # has A/B bytes only when its respective packet is consumed.
        assert ib[0]['address'] == ib[1]['address'] and value(ib[0]) != value(ib[1])
        assert all(not e['observed_bytes_hex'] for e in records if e['kind'] in ('EDGE', 'STREAM'))
        (output / (mode + '-consumption.json')).write_text(json.dumps(dict(receipt=receipt, observations=records), indent=2)+'\n')
        rows.append(dict(case=mode+'-AB-IB-CE-producers', status='PASS', receipt=receipt))
        variants = {'missing-send': rewrite(cap.read_bytes(), drop=1),
                    'missing-own': rewrite(cap.read_bytes(), drop=2),
                    'missing-bind': rewrite(cap.read_bytes(), drop=3),
                    'missing-edge': rewrite(cap.read_bytes(), drop=8),
                    'missing-packet': rewrite(cap.read_bytes(), drop=7),
                    'missing-cpu-bytes': rewrite(cap.read_bytes(), empty=9),
                    'missing-producer-bytes': rewrite(cap.read_bytes(), empty=10)}
        for name, data in variants.items():
            path = output / (mode + '-' + name + '.partial'); path.write_bytes(data)
        rejected = [fixtures / (mode+'-'+x+'.partial') for x in
                    ('interrupted', 'corrupt', 'invalid', 'budget', 'source_bound', 'overflow')]
        rejected += [output / (mode+'-'+x+'.partial') for x in variants]
        for path in rejected:
            target = adapter.Journal()
            try:
                adapter.consume(path, target, repo)
            except adapter.Rejected as error:
                assert target.records == [], 'rejection must precede ALL consumer calls'
                rows.append(dict(case=path.stem, status='PASS_REJECTED', reason=str(error),
                                 sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
            else:
                raise AssertionError('accepted '+str(path))
        external = adapter.Journal()
        adapter.consume(fixtures/(mode+'-external.partial'), external, repo)
        packet = next(e for e in external.records if e['kind']=='PACKET')
        assert packet['binding']['ticket'] is None and packet['packet_guest_va'] is None
        rows.append(dict(case=mode+'-external-null-identities', status='PASS'))
    result = dict(task='T2755', scope='CONTROLLED_FIXTURE_READER_TO_CONSUMER_ONLY',
                  owners_reproduced=False, backend_executed=False, tests=rows)
    (output/'tests.json').write_text(json.dumps(result, indent=2)+'\n')
    print('PASS', len(rows), 'directed cases; no native/Vulkan execution')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[2])
    p.add_argument('--fixtures', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); run(a.repo, a.fixtures, a.output)
