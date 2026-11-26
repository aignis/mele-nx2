#!/usr/bin/env python3
"""Offline memory accounting for a T267 Loading sample; captures remain local.

Usage: loading_memory.py GAME_DIR FLIP OUTPUT_JSON
The census counts touches since T257_BEGIN, not RSS or live allocations. Heap
counter records, when present, are sampled under the allocator lock just before
that flip's census. Concurrent guest threads can progress between the two.
"""
import collections
import hashlib
import json
import re
import struct
import sys
from pathlib import Path
import census


def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda: f.read(4 << 20), b''):
            h.update(b)
    return h.hexdigest()


def audit_oodle(game, flip, expected):
    live, current, peak, allocations, releases = {}, 0, 0, 0, 0
    callers, reconciled = set(), []
    for line in (game/'qemu.log').read_text().splitlines():
        a = re.match(r'LOADING_OODLE_ALLOC p=(\d+) n=(\d+) ret=(\d+)', line)
        f = re.match(r'LOADING_OODLE_FREE p=(\d+) n=(\d+) usable=(\d+)', line)
        if a:
            pointer, size, caller = map(int, a.groups())
            callers.add(caller)
            if pointer:
                assert pointer not in live
                live[pointer] = size
                current += size
                peak = max(peak, current)
                allocations += 1
        if f:
            pointer, size, _ = map(int, f.groups())
            assert live.pop(pointer) == size
            current -= size
            releases += 1
        if line.startswith('LOADING_MEMORY '):
            values = {k:int(v) for k,v in re.findall(r'(\w+)=(\d+)', line)}
            assert current == values['oodle_requested'], 'counter/event order mismatch'
            reconciled.append(values['flip'])
            if values['flip'] == flip:
                break
    assert current == expected and reconciled[-1] == flip
    # Audit the actual observed return, not merely its location in a library range.
    assert callers == {0x441f8}, 'new callback caller requires disassembly review'
    cap = game/'jobdump'/('flip_%03d.me1cap' % flip)
    with cap.open('rb') as f:
        header = struct.unpack('<6I', f.read(24))
        assert header[:3] == (0x4631454d,0x454d4152,1) and header[4] == 1
        f.seek(24+header[3]*32)
        assert struct.unpack('<2Q',f.read(16)) == (0,0xe0000000)
        payload = f.tell()
        f.seek(payload+0x26013b0)
        assert struct.unpack('<2Q',f.read(16)) == (0x106390,0x1063a0)
    command = json.loads((game/'command.json').read_text())['command']
    image = Path(next(x.split('=',1)[1] for x in command if x.startswith('ME1_GUEST_IMAGE=')))
    with image.open('rb') as f:
        f.seek(0x441e3)
        code = f.read(0x441f8-0x441e3)
    assert code[:3] == bytes.fromhex('488d05') and code[-2:] == bytes.fromhex('ff10')
    assert 0x441ea+struct.unpack_from('<i',code,3)[0] == 0x26013b0
    return dict(peak_requested_before_sample=peak, allocations=allocations, releases=releases,
                requested_at_sample=current, audited_callers=list(callers),
                reconciled_flips=reconciled, image_sha256=digest(image),
                proof='captured callbacks and original x86 RIP reference + indirect call verified')


def analyze(game, flip):
    snapshot = game / ('career_%d.bin' % flip)
    header, pages = census.load(snapshot)
    assert header['flip'] == flip and header['page_size'] == 4096
    assert header['records'] == len(pages), 'concurrent census count mismatch'
    assert len({r['page'] for r in pages}) == len(pages), 'duplicate page'
    log_path = game / 'qemu.log'
    log = log_path.read_text(errors='replace')
    marker = 'T257_SNAPSHOT tag=career_%d flip=%d ' % (flip, flip)
    assert log.count(marker) == 1
    prefix = log.split(marker)[0]
    image = int(re.search(r'HOST_IMAGE_LOAD bytes=(\d+)', log)[1])
    reserved = header['pages'] * 4096
    assert reserved == 0xe0000000
    regions = [('image', 0, (image+4095)//4096*4096),
               ('runtime_gap_stacks_tls', (image+4095)//4096*4096, 0x10001000),
               ('heap', 0x10001000, 0x40000000),
               ('direct', 0x40000000, reserved)]
    region_rows = []
    for name, lo, hi in regions:
        rows = [p for p in pages if lo <= p['page']*4096 < hi]
        region_rows.append(dict(consumer=name, start=lo, end=hi,
            reserved_window_bytes=hi-lo, touched_bytes=len(rows)*4096,
            read_before_write_bytes=sum(r['read'] for r in rows)*4096,
            written_bytes=sum(r['write'] for r in rows)*4096,
            source=str(snapshot), overlap='inside guest arena; read/write overlap each other'))
    touched = len(pages)*4096
    assert sum(r['touched_bytes'] for r in region_rows) == touched
    direct = [int(v,16) for v in re.findall(r'\[dm\] alloc len=0x([0-9a-f]+)', prefix)]
    # Monotonic allocator: releases/maps do not allocate a second backing store.
    heap_records = re.findall(r'^LOADING_MEMORY flip=%d (.*)$' % flip, log, re.M)
    heap = None
    if heap_records:
        assert len(heap_records) == 1
        heap = {k: int(v) for k,v in re.findall(r'(\w+)=(\d+)', heap_records[0])}
        assert heap['oodle_usable'] <= heap['live_usable']
        assert heap['top']-heap['base'] == heap['live_usable']+heap['live_headers']+heap['free_extents']
        assert heap['end']-heap['base'] == heap['top']-heap['base']+heap['wilderness']
    ooz_records = re.findall(r'^LOADING_OOZ flip=%d live_requested=(\d+)$' % flip, log, re.M)
    return dict(flip=flip, page_size=4096,
        sources={str(snapshot): digest(snapshot), str(log_path): digest(log_path)},
        consumers=[
            dict(consumer='guest_arena', bytes=reserved, metric='virtual reservation MAP_NORESERVE',
                 source='HOST_ARENA_MAP; lift_guest_arena.c', overlap='contains every guest range below; not RSS'),
            dict(consumer='guest_pages_touched', bytes=touched, metric='unique pages since census start',
                 source=str(snapshot), overlap='subset of arena; includes freed pages and host/HLE touches'),
            dict(consumer='guest_image', bytes=image, metric='loaded image bytes before census start',
                 source='HOST_IMAGE_LOAD', overlap='inside arena; census excludes initial image load'),
            dict(consumer='guest_heap_live', bytes=heap['live_usable'] if heap else None,
                 metric='live allocator usable payload incl padding and parent blocks for suballocations',
                 source='LOADING_MEMORY under g_heap_lock' if heap else 'not recorded in this historical run',
                 overlap='inside heap and arena; includes native Oodle callback allocations; not UE suballocation live bytes'),
            dict(consumer='guest_heap_live_headers', bytes=heap['live_headers'] if heap else None,
                 metric='16-byte boundary header per live allocator block', source='LOADING_MEMORY live_headers',
                 overlap='inside heap capacity; separate from live usable payload'),
            dict(consumer='guest_heap_free_extents', bytes=heap['free_extents'] if heap else None,
                 metric='free extents including their metadata', source='LOADING_MEMORY free_extents',
                 overlap='inside heap capacity; not a live consumer; may include previously touched pages'),
            dict(consumer='guest_heap_wilderness', bytes=heap['wilderness'] if heap else None,
                 metric='capacity above current allocator top', source='LOADING_MEMORY wilderness',
                 overlap='inside heap capacity; may include previously freed/touched memory'),
            dict(consumer='guest_direct_reservations', bytes=sum(direct), allocations=direct,
                 metric='successful monotonic backing allocations before sample', source='[dm] alloc len in qemu.log; libc_shims.c',
                 overlap='inside arena/direct window; maps and textures within these blocks add no separate reservation'),
            dict(consumer='native_oodle_guest_reservations', bytes=heap['oodle_requested'] if heap and not heap['oodle_lost'] else None,
                 usable_bytes=heap['oodle_usable'] if heap and not heap['oodle_lost'] else None,
                 metric='requested callback bytes, with usable capacity reported separately; includes Oodle internal suballocations',
                 source='LOADING_MEMORY counters; callbacks [0x26013b0]=0x106390 -> memalign and [0x26013b8]=0x1063a0 -> free',
                 overlap='subset of guest_heap_live; internal suballocations stay inside callback blocks'),
            dict(consumer='ooz_host_scratch', bytes=int(ooz_records[0]) if len(ooz_records)==1 else None, metric='live requested scratch, excluding host malloc retention/metadata and diagnostic prefix',
                 source='LOADING_OOZ; lift_hle_oodle.c ooz_malloc/free use host malloc/free',
                 overlap='inside host malloc allocations, outside guest arena; not host allocator retained capacity'),
            dict(consumer='diagnostic_census_tables', bytes=header['pages']*65,
                 metric='virtual reservation, one state byte and two 32-byte first-access records per page',
                 source='t257_begin_range mmap sizes', overlap='outside guest arena; diagnostics only, not NRO usage or RSS'),
            dict(consumer='diagnostic_oodle_tracker', bytes=16384*24 if heap else 0,
                 metric='static table capacity', source='loading_memory_heap.h LoadingOodleBlock[16384]',
                 overlap='host executable BSS; diagnostics only; not guest heap'),
            dict(consumer='host_threads_and_qemu', bytes=None, source='pthread_attr_setstacksize=4MiB plus QEMU host resources',
                 overlap='outside guest arena; no physical-residency or complete host-allocator census'),
            dict(consumer='vulkan_allocations', bytes=None, source='VC_MOCK=1, lift_vc_mock.c',
                 overlap='not observable: mock creates no Vulkan objects; zero mock GPU allocation is not console usage'),
            dict(consumer='videocore_buffer_cache', bytes=None, source='VC_MOCK=1, mock_submit_gfx/mock_invalidate_memory',
                 overlap='not observable: validates ABI only; no real cache, retirements, staging or device buffers')],
        regions=region_rows, heap_counters=heap,
        oodle_audit=audit_oodle(game,flip,heap['oodle_requested']) if heap else None,
        limits=['No additive total across nested metrics.',
                'Oodle input/output buffers may be guest/UE suballocations of existing heap or direct blocks; callback scratch alone is attributed, not all bytes passed to the decoder.',
                'Census and capture are sequential samples during one flip, not a global stop-the-world snapshot.',
                'Presented-image proof requires ordered replay of the local captures for the selected flip; raw capture alone is insufficient.',
                'Vulkan allocations made by offline PC replay are not memory of the QEMU run.',
                'Live UE suballocations must remain inside their parent allocator blocks; not measured here.',
                'Historical heap headers race writers; a partial block walk cannot supply an exact live total.',
                'Oodle requested and usable bytes are alternative nested metrics, not additive; callback return-range attribution must be audited from LOADING_OODLE_ALLOC records.'])


if __name__ == '__main__':
    result = analyze(Path(sys.argv[1]), int(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(dict(flip=result['flip'], consumers=result['consumers'])))
