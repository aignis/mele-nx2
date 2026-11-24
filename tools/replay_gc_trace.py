#!/usr/bin/env python3
"""Strict 5b/v1 accounting replay. Selection-policy replay requires more E3 events.

The E2 envelope decoder is imported unchanged. --stream-kind opts into the TEST
binding documented in docs/reports/gc-replay-v1-20261124/README.md; no production
kind/layout is inferred. Logical victim bytes are not physical VMA freed bytes.
"""
import argparse
import json
import struct
import sys
from dataclasses import dataclass

from read_gc_trace import STATUS_KIND, TraceError, iter_trace

HEADER = struct.Struct('<Q6I')
EVENT = struct.Struct('<HHI24s')
MAGIC = 0x314235434731454D
NAMES = ('RUN_BEGIN', 'BUFFER_CREATE', 'BUFFER_DESTROY', 'IMAGE_CREATE',
         'IMAGE_DESTROY', 'FIRST_USE', 'JOIN_OVERLAP', 'GC_DECISION',
         'OOM_REQUEST', 'VMA_HEAP', 'LIVE_ALLOCS', 'DMA_MARK', 'END')
LAYOUTS = ('QQQ', 'IQIHBB', 'I', 'IQIHBB', 'I', 'IH', 'IIQI', 'IBBI',
           'QI', 'IQQI', 'III', 'I', 'QI')
MISSING = [
    'TRANSPORT_BINDING: production kind ID(s), header location, payload packing/offsets, '
    'inner seq vs envelope attempt ticket and serialization across producers',
    'GC_BEGIN: gc_id, mode/enabled, force/aggressive, total_used_memory, '
    'min_gc_memory, critical_gc_memory, ticks_to_destroy, max_deletions, scan_limit',
    'LRU_UPDATE: buffer id+generation, lru_tick and stable LRU position/tie order on EVERY '
    'touch (FIRST_USE alone is insufficient); GC_BEGIN initial cursor/order',
    'CANDIDATE_STATE: gc_id, buffer id+generation, lru_tick, '
    'six exclusion bits BEFORE selection (GC_DECISION.reason is the outcome)',
    'GC_END: gc_id, scanned count, stop reason, evicted IDs/count and bytes; '
    'BUFFER_DESTROY: gc_id/cause and identity generation',
    'OOM_CHECKPOINT: allocation request/result, coherent per-heap allocated/used peaks, '
    'all allocations including staging/images/retired resources and deferred-free timing',
]


class ReplayError(TraceError):
    pass


@dataclass
class Resource:
    address: int
    size: int
    usage: int
    dedicated: int
    generation: int
    dma: bool = False


class Session:
    def __init__(self, raw, identity=None):
        if len(raw) != HEADER.size:
            raise ReplayError('truncated 5b header')
        magic, version, header_size, record_size, flags, self.loss, reserved = HEADER.unpack(raw)
        if (magic, version, header_size, record_size, flags) != (MAGIC, 1, 32, 32, 0):
            raise ReplayError('invalid 5b magic/version/sizes/flags')
        # Offset 28 is unspecified by E3 v1. It is not interpreted as another field.
        if self.loss:
            raise ReplayError('5b header loss_counter is nonzero')
        self.identity = identity
        self.count = 0
        self.tick = 0
        self.ended = False
        self.buffers = {}
        self.images = {}
        self.generations = {}
        self.gc = None
        self.gcs = []
        self.oom = []
        self.heaps = []
        self.logical_live = 0
        self.logical_peak = 0
        self.run = None
        self.observed = dict.fromkeys(NAMES, 0)

    def fail(self, message):
        raise ReplayError(f'event={self.count} tick={self.tick}: {message}')

    def resource(self, table, resource_id):
        if resource_id not in table:
            self.fail(f'unknown live resource id={resource_id}')
        return table[resource_id]

    def finish_gc(self):
        if self.gc is None:
            return
        expected = self.gc['recorded_victim_ids']
        actual = self.gc['destroyed_victim_ids']
        if expected != actual:
            self.fail(f'GC victim mismatch: recorded={expected}, destroyed={actual}')
        if self.gc['recorded_bytes'] != self.gc['destroyed_bytes']:
            self.fail('GC freed-byte mismatch')
        self.gc['match'] = True
        self.gcs.append(self.gc)
        self.gc = None

    def feed(self, raw, submit=None):
        if len(raw) != EVENT.size:
            self.fail('truncated 5b event')
        if self.ended:
            self.fail('event after END')
        kind, seq, tick, payload = EVENT.unpack(raw)
        if kind >= len(NAMES):
            self.fail(f'unknown 5b event type={kind}')
        self.count += 1
        if seq != self.count % 65536:
            self.fail(f'5b sequence gap: expected={self.count % 65536}, actual={seq}')
        if submit is not None and submit != tick:
            self.fail(f'envelope submit={submit} differs from event tick={tick}')
        if tick < self.tick:
            self.fail(f'5b tick regression to {tick}')
        if tick != self.tick:
            self.finish_gc()
        self.tick = tick
        self.observed[NAMES[kind]] += 1
        fields = struct.unpack_from('<' + LAYOUTS[kind], payload)
        if self.count == 1 and (kind != 0 or tick != 0):
            self.fail('first event must be RUN_BEGIN, tick=0, seq=1')
        if kind == 0:
            if self.count != 1:
                self.fail('duplicate RUN_BEGIN')
            self.run = dict(zip(('run_id', 'random_a', 'random_b'), fields))
        elif kind in (1, 3):
            resource_id, address, size, usage, dedicated, reserved = fields
            table = self.buffers if kind == 1 else self.images
            if resource_id in table or usage > 3 or dedicated > 1 or reserved:
                self.fail('duplicate resource or invalid creation flags')
            key = (kind, resource_id)
            generation = self.generations.get(key, 0) + 1
            self.generations[key] = generation
            table[resource_id] = Resource(address, size, usage, dedicated, generation)
            self.logical_live += size
            self.logical_peak = max(self.logical_peak, self.logical_live)
        elif kind in (2, 4):
            resource_id, = fields
            table = self.buffers if kind == 2 else self.images
            resource = self.resource(table, resource_id)
            if kind == 2 and self.gc and resource_id in self.gc['recorded_victim_ids']:
                self.gc['destroyed_victim_ids'].append(resource_id)
                self.gc['destroyed_bytes'] += resource.size
            self.logical_live -= resource.size
            del table[resource_id]
        elif kind == 5:
            resource_id, resource_kind = fields
            if resource_kind not in (0, 1):
                self.fail('invalid FIRST_USE.kind')
            self.resource(self.buffers if resource_kind == 0 else self.images, resource_id)
            # FIRST_USE is not an LRU touch stream. Never infer later LRU state here.
        elif kind == 6:
            new_id, old_id, address, size = fields
            new = self.resource(self.buffers, new_id)
            old = self.resource(self.buffers, old_id)
            if new_id == old_id or (new.address, new.size) != (address, size):
                self.fail('JOIN_OVERLAP identity/range mismatch')
            new.dma |= old.dma
        elif kind == 7:
            resource_id, decision, reason, size = fields
            resource = self.resource(self.buffers, resource_id)
            if decision not in (0, 1) or reason & ~63 or size != resource.size:
                self.fail('invalid GC_DECISION/bytes')
            if (decision == 1 and reason) or (decision == 0 and not reason):
                self.fail('GC_DECISION contradicts clean-only rule')
            if resource.dma and (decision == 1 or not reason & 8):
                self.fail('GC_DECISION contradicts persistent DMA exposure')
            if self.gc is None:
                self.gc = {'tick': tick, 'recorded_victim_ids': [], 'destroyed_victim_ids': [],
                           'recorded_bytes': 0, 'destroyed_bytes': 0, 'omitted_bytes': 0,
                           'omissions': [], 'decisions': []}
            if resource_id in self.gc['decisions']:
                self.fail('duplicate GC_DECISION id in submit (gc_id missing in v1)')
            self.gc['decisions'].append(resource_id)
            if decision:
                self.gc['recorded_victim_ids'].append(resource_id)
                self.gc['recorded_bytes'] += size
            else:
                self.gc['omitted_bytes'] += size
                self.gc['omissions'].append({'id': resource_id, 'reason': reason, 'bytes': size})
        elif kind == 8:
            size, heap_index = fields
            self.oom.append({'tick': tick, 'request_bytes': size, 'heap_index': heap_index,
                             'logical_live_bytes': self.logical_live,
                             'physical_oom_peak_verified': False})
        elif kind == 9:
            self.heaps.append(dict(zip(('heap_index', 'bytes_allocated', 'bytes_used',
                                       'allocation_count'), fields), tick=tick))
        elif kind == 10:
            buffers, images, vma_count = fields
            if (buffers, images) != (len(self.buffers), len(self.images)):
                self.fail('LIVE_ALLOCS resource counts disagree with lifecycle')
            # vma_count includes allocations absent from v1 lifecycle; not inferred.
        elif kind == 11:
            self.resource(self.buffers, fields[0]).dma = True
        elif kind == 12:
            count, loss = fields
            if loss or count != self.count:
                self.fail(f'END count/loss mismatch: count={count}, read={self.count}, loss={loss}')
            self.finish_gc()
            self.ended = True

    def finish(self):
        if not self.ended:
            self.fail('missing END; 5b session incomplete')
        return {'identity': self.identity, 'run': self.run, 'record_count': self.count,
                'event_counts': self.observed, 'gc': self.gcs, 'oom': self.oom,
                'vma_heap_samples': self.heaps, 'logical_peak_bytes': self.logical_peak,
                'logical_live_bytes': self.logical_live,
                'bytes_unit': 'logical Buffer.SizeBytes, NOT physical VMA freed bytes'}


def replay(path, stream_kind=None):
    sessions = []
    if stream_kind is None:
        with open(path, 'rb') as stream:
            session = Session(stream.read(32))
            while True:
                raw = stream.read(32)
                if not raw:
                    break
                session.feed(raw)
            sessions.append(session.finish())
        binding = 'raw E3 v1, packed LE payload assumption; no E2 envelope'
    else:
        if not 0 < stream_kind < STATUS_KIND:
            raise ReplayError('stream kind outside E2 data-kind range')
        session = None
        identity = None
        terminal = False
        tickets = set()
        event_bytes = 0
        for frame in iter_trace(path):
            if frame.get('header'):
                identity = frame
                session = None
                terminal = False
                tickets = set()
                event_bytes = 0
            elif 'status' in frame:
                status = frame['status']
                if not status['final']:
                    continue  # Intermediate snapshots are not transactional.
                if status['final'] != 1:
                    raise ReplayError('invalid terminal final flag')
                bad = [name for name in ('dropped_busy', 'dropped_queue', 'dropped_budget',
                       'dropped_invalid', 'dropped_unavailable', 'write_failed', 'queued',
                       'last_errno', 'fsync_errors') if status[name]]
                if bad:
                    raise ReplayError('non-lossless terminal status: ' + ','.join(bad))
                count = len(tickets)
                # Attempt tickets can be reordered across producers. Check coverage,
                # never sort events or require monotonic envelope file order.
                if (not count or min(tickets) != 1 or max(tickets) != count or
                        any(status[name] != count for name in ('attempted', 'accepted', 'written'))):
                    raise ReplayError('E2 event sequence gap/count mismatch')
                if status['bytes_accepted'] != event_bytes or status['bytes_written'] != event_bytes:
                    raise ReplayError('E2 terminal byte count mismatch')
                if session is None:
                    raise ReplayError('missing 5b stream header')
                sessions.append(session.finish())
                terminal = True
            else:
                if frame['kind'] != stream_kind or len(frame['payload']) != 32:
                    raise ReplayError('frame does not match explicitly selected TEST record binding')
                tickets.add(frame['seq'])
                event_bytes += 48 + len(frame['payload'])
                if session is None:
                    if frame['submit']:
                        raise ReplayError('5b header frame submit must be zero in TEST binding')
                    session = Session(frame['payload'], identity)
                else:
                    session.feed(frame['payload'], frame['submit'])
        if not terminal:
            raise ReplayError('missing terminal session')
        binding = f'EXPERIMENTAL E2 record binding, kind={stream_kind:#x}; NOT approved by E3'
    return {'qualification': 'accounting replay only; independent victim selection NOT reproduced',
            'policy_replay_ready': False, 'calibrated': False, 'binding': binding,
            'gc_grouping': 'one GC group per tick; v1 lacks gc_id and empty-GC boundaries',
            'missing_contract': MISSING, 'sessions': sessions}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('trace')
    parser.add_argument('--stream-kind', type=lambda value: int(value, 0),
                        help='explicitly select experimental E2 record binding and kind')
    parser.add_argument('--require-policy', action='store_true',
                        help='fail until E3 supplies independently replayable selector state')
    args = parser.parse_args()
    try:
        result = replay(args.trace, args.stream_kind)
        if args.require_policy:
            raise ReplayError('policy replay unavailable: ' + '; '.join(MISSING))
    except (TraceError, OSError, UnicodeError, struct.error) as error:
        print(json.dumps({'error': str(error)}), file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
