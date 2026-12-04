"""V3 temporal consumption boundary; no Vulkan or memory reconstruction.

Bank integration: consume(path, sink, repo), where sink.event(metadata, bytes)
receives every event in capture order. Bytes exist only for that observation;
addresses are opaque identities, never host pointers to dereference.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import json
import subprocess
import types

READER_COMMIT = 'ed998905c36d247f1493672285308a901796c195'
READER_PATH = 'scripts/t2736/read.py'


class Rejected(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise Rejected(reason)


def reader(repo):
    blob = subprocess.check_output(['git', '-C', str(repo), 'show',
                                    READER_COMMIT + ':' + READER_PATH])
    module = types.ModuleType('t2736_pinned_reader')
    exec(compile(blob, READER_PATH, 'exec'), module.__dict__)
    return module, hashlib.sha256(blob).hexdigest()


def validate(doc):
    """Preflight everything before any sink side effect. Never repair input."""
    require(doc['accepted_diagnostic_prefix'], 'V3_REJECTED:' + ','.join(doc['errors']))
    events = doc['events']
    require(bool(events), 'EMPTY_CAPTURE')
    epoch = events[0]['epoch']
    byseq = {e['seq']: e for e in events}
    streams = {}
    active = set()
    used_edges = set()
    previous = 0
    for e in events:
        k = e['kind']; seq = e['seq']; key = (e['source'], e['task'])
        require(seq > previous and e['epoch'] == epoch, 'ORDER_OR_EPOCH:' + str(seq))
        previous = seq
        data = bytes.fromhex(e['payload_hex'])
        if k in ('SEND', 'EXTERNAL_ROOT'):
            require(len(data) == 4 * e['count'] and bool(data), 'MISSING_ROOT_BYTES')
        if k == 'ENTER':
            require(key not in active, 'DUPLICATE_ENTER')
            active.add(key)
        if k == 'STREAM':
            require(key in active and not data, 'STREAM_OUTSIDE_TASK_OR_SPECULATIVE_BYTES')
            streams[key + (e['stream'],)] = dict(event=e, cursor=0)
        if k in ('PACKET', 'CPU_WRITE', 'GPU_RECORD'):
            require(key in active, 'CONSUMPTION_OUTSIDE_TASK')
            binding = e['binding']; st = e['stream_version']
            require(binding is not None and binding['queue_id'] is not None and st is not None,
                    'MISSING_QUEUE_OR_STREAM')
            current = streams.get(key + (e['stream'],))
            require(current is not None and current['event']['seq'] == st['version'],
                    'STALE_STREAM_VERSION')
            require(e['consumption_version'] == seq, 'MISSING_CONSUMPTION_VERSION')
            root = st['root']; parent = st['parent']
            if root:
                send = byseq.get(root['send_version']); own = byseq.get(root['owned_version'])
                require(send is not None and own is not None, 'MISSING_SEND_OR_OWN')
                require(send['kind'] in ('SEND', 'EXTERNAL_ROOT') and
                        own['kind'] in ('OWN', 'EXTERNAL_ROOT') and
                        send['seq'] <= own['seq'] < st['version'] and
                        send['count'] == own['count'] == current['event']['count'] and
                        send['guest_va'] == own['guest_va'] and
                        send['route'] == own['route'] == e['route'], 'ROOT_VERSION_MISMATCH')
            else:
                require(parent is not None and parent['seq'] < st['version'], 'MISSING_EDGE')
                p = streams.get(key + (parent['stream'],))
                require(p is not None and p['event']['seq'] < parent['seq'] and
                        parent['count'] == current['event']['count'] and
                        parent['address'] == st['base'] and
                        parent['route'] == e['route'], 'MISSING_PARENT_STREAM')
                if current['cursor'] == 0:
                    require(parent['seq'] not in used_edges, 'REUSED_EDGE')
                    used_edges.add(parent['seq'])
            if k == 'PACKET':
                require(len(data) == 4 * e['count'] and len(data) >= 4, 'MISSING_PACKET_BYTES')
                header = int.from_bytes(data[:4], 'little'); kind = header >> 30
                count = 1 if kind == 2 else ((header >> 16) & 0x3fff) + 2
                require(kind in (2, 3) and (e['route'] != 1 or kind == 3) and
                        count == e['count'] and header == e['aux'], 'INVALID_OR_TRUNCATED_PACKET')
                require(e['address'] == st['base'] + current['cursor'] * 4 and
                        current['cursor'] + count <= current['event']['count'], 'PACKET_GAP_OR_RANGE')
                current['cursor'] += count
            else:
                packet = byseq.get(e['effective_packet_version'])
                require(packet is not None and packet['kind'] == 'PACKET' and
                        packet['seq'] < seq and packet['source'] == e['source'] and
                        packet['task'] == e['task'] and packet['stream'] == e['stream'] and
                        packet['stream_version']['version'] == st['version'], 'MISSING_PRODUCER_PACKET')
                if k == 'GPU_RECORD' and e['aux'] == 4 and e['route'] == 2:
                    # Uploaded T2775 GDS producer: count is semantic num_dwords,
                    # while the physical payload is always three uint64 arguments.
                    import struct
                    require(len(data) == 24, 'INVALID_GDS_ARGUMENT_BYTES')
                    dst, gds_index, num_dwords = struct.unpack('<3Q', data)
                    header = int.from_bytes(bytes.fromhex(packet['payload_hex'])[:4], 'little')
                    require((header >> 30) == 3 and ((header >> 8) & 255) == 0x49,
                            'GDS_WITHOUT_RELEASE_MEM')
                    require(gds_index <= 0xffff and num_dwords <= 0xffff and
                            e['count'] == num_dwords, 'GDS_SEMANTIC_COUNT_MISMATCH')
                else:
                    require(len(data) == e['count'] * (8 if k == 'GPU_RECORD' else 1) and
                            bool(data), 'MISSING_PRODUCER_PAYLOAD')
        if k == 'LEAVE':
            require(key in active, 'LEAVE_WITHOUT_ENTER')
            require(all(s['cursor'] == s['event']['count'] for sk, s in streams.items()
                        if sk[:2] == key), 'MISSING_STREAM_CONSUMPTION')
            active.remove(key)
    require(not active, 'OPEN_TASK')


def consume(path, sink, repo):
    # Pin both the reader and the file bytes used throughout preflight/dispatch.
    module, reader_hash = reader(repo)
    capture = Path(path).read_bytes()
    # Keep the existing parser unchanged; inject its one read from immutable
    # bytes so preflight and receipt cannot observe different file versions.
    module.Path = lambda unused: types.SimpleNamespace(read_bytes=lambda: capture)
    try:
        doc = module.read(path)
        validate(doc)
    except (AssertionError, KeyError, TypeError, IndexError) as error:
        raise Rejected('MALFORMED_CAPTURE:' + str(error)) from error
    for e in doc['events']:
        metadata = copy.deepcopy(e)
        payload = bytes.fromhex(metadata.pop('payload_hex'))
        sink.event(metadata, payload)
    return dict(task='T2755', status='CP_CONSUMPTION_ONLY',
                consumer_schema='T2851_GDS_THREE_U64_ARGUMENTS',
                capture_sha256=hashlib.sha256(capture).hexdigest(),
                reader_commit=READER_COMMIT, reader_sha256=reader_hash,
                events=len(doc['events']), backend_executed=False,
                owners_reproduced=False, gpu_completion_accredited=False)


class Journal:
    """Diagnostic consumer, not a native decoder. No address-indexed memory map."""
    def __init__(self):
        self.records = []

    def event(self, metadata, payload):
        self.records.append(dict(metadata, observed_bytes_hex=payload.hex()))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('capture', type=Path)
    p.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[2])
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args(); sink = Journal()
    try:
        receipt = consume(a.capture, sink, a.repo)
    except (Rejected, OSError, ValueError) as error:
        receipt = dict(task='T2755', status='REJECTED', reason=str(error),
                       backend_executed=False, owners_reproduced=False)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(json.dumps(dict(receipt=receipt, observations=sink.records), indent=2) + '\n')
    print(receipt['status'])
    raise SystemExit(2 if receipt['status'] == 'REJECTED' else 0)
