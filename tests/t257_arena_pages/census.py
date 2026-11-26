#!/usr/bin/env python3
"""T257 snapshot reader and classifier (snapshots written by runtime/host/t257_page_census.c)."""
import bisect
import re
import struct
import subprocess
from pathlib import Path

HEADER = struct.Struct('<8s10Q')
RECORD = struct.Struct('<IBBBBQQQQQQII')
ST_R, ST_W, ST_INFER = 1, 2, 16
CTX = {0: None, 1: 'io_read', 2: 'io_write'}
HEADER_FIELDS = ['page_size', 'pages', 'flip', 'base', 'records', 'faults', 'esr_seen', 'esr_missing', 'inferred_write_only', 't_ns']


def load(path):
    data = Path(path).read_bytes()
    magic, *values = HEADER.unpack_from(data, 0)
    assert magic == b'T257SNP1', magic
    header = dict(zip(HEADER_FIELDS, values))
    body = data[HEADER.size:]
    assert len(body) == header['records'] * RECORD.size or len(body) % RECORD.size == 0, (len(body), header)
    rows = []
    for off in range(0, len(body), RECORD.size):
        page, state, ctx_r, ctx_w, _, pc_r, lr_r, seq_r, pc_w, lr_w, seq_w, tid_r, tid_w = RECORD.unpack_from(body, off)
        rows.append(dict(page=page, read=bool(state & ST_R), write=bool(state & ST_W), inferred=bool(state & ST_INFER),
                         ctx_r=CTX[ctx_r], ctx_w=CTX[ctx_w], pc_r=pc_r, lr_r=lr_r, seq_r=seq_r, pc_w=pc_w, lr_w=lr_w,
                         seq_w=seq_w, tid_r=tid_r, tid_w=tid_w))
    return header, rows


class LinkMap:
    """Maps a host PC to the object that defines it, from the GNU ld map of .text input sections."""

    def __init__(self, map_path):
        starts, rows = [], []
        pending = None
        text = Path(map_path).read_text(errors='replace').splitlines()
        rx_full = re.compile(r'^ (\.text\S*)\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S.*)$')
        rx_name = re.compile(r'^ (\.text\S*)\s*$')
        rx_cont = re.compile(r'^\s+0x([0-9a-f]+)\s+0x([0-9a-f]+)\s+(\S.*)$')
        for line in text:
            m = rx_full.match(line)
            if m:
                rows.append((int(m.group(2), 16), int(m.group(3), 16), m.group(4).strip()))
                pending = None
                continue
            m = rx_name.match(line)
            if m:
                pending = m.group(1)
                continue
            if pending:
                m = rx_cont.match(line)
                if m:
                    rows.append((int(m.group(1), 16), int(m.group(2), 16), m.group(3).strip()))
                pending = None
        rows = sorted(r for r in rows if r[1])
        self.rows = rows
        self.starts = [r[0] for r in rows]

    def obj(self, pc):
        i = bisect.bisect_right(self.starts, pc) - 1
        if i >= 0 and self.rows[i][0] <= pc < self.rows[i][0] + self.rows[i][1]:
            return self.rows[i][2]
        return None


class Symbols:
    def __init__(self, binary, nm='aarch64-linux-gnu-nm'):
        out = subprocess.run([nm, '-n', '--defined-only', str(binary)], text=True, capture_output=True, check=True).stdout
        rows = []
        for line in out.splitlines():
            parts = line.split()
            if len(parts) == 3 and parts[1] in 'tTwW':
                rows.append((int(parts[0], 16), parts[2]))
        self.addr = [r[0] for r in rows]
        self.name = [r[1] for r in rows]

    def sym(self, pc):
        i = bisect.bisect_right(self.addr, pc) - 1
        return self.name[i] if i >= 0 else None


# guest_libc: libc calls the guest makes (memcpy/memset/strings) served by the fast HLE path; hle_heap: guest
# malloc/realloc served by lift_heap.  Both act on the guest's behalf, unlike the other HLE/GPU/runtime owners.
GPU = ('sw_gnm_driver', 'lift_pm4_queue', 'lift_vc_mock', 'lift_videocore_bridge', 'lift_render_job', 'lift_videoout',
       'vc_dispatch')
GUEST_LIBC = ('lift_fast_libc',)
HLE_HEAP = ('lift_heap',)
HLE = ('sw_libc_shims', 'sw_libm_shims', 'shims_gen', 'imports_gen', 'lift_hle_', 'oodle',
       'ooz_glue', 'sw_heapwatch', 'lift_equeue', 'lift_audio', 'bink_yield', 'lift_2c0', 'objects_gen')
RUNTIME = ('lift_threads', 'lift_sync', 'lift_dispatch', 'guest_context', 'sw_trampoline', 'dispatch_guest', 'guest_call',
           'sw_threads_asm', 'lift_spin_yield', 'lift_cpu_fault', 'main.o', 'lift_placeholders', 'lift_guest_arena',
           'dispatch_gen', 'import_map', 't1_progress')


def owner(obj):
    if obj is None:
        return 'unknown'
    base = obj.rsplit('/', 1)[-1]
    if re.match(r'code_\d+\.o$', base) or base == 'guest_modules_synth.o':
        return 'guest'
    if 'libc.a(' in obj or 'libgcc' in obj or 'libpthread' in obj or base == 't257_page_census.o':
        return 'libc'  # host helpers (incl. the census memset wrapper): attributed to their caller
    for kind, names in (('gpu', GPU), ('guest_libc', GUEST_LIBC), ('hle_heap', HLE_HEAP), ('hle', HLE), ('runtime', RUNTIME)):
        if any(n in base for n in names):
            return kind
    return 'other:' + base


def classify(row, kind, link):
    """kind 'r' or 'w'.  Explicit I/O context wins; host libc helpers are attributed to their caller (LR).
    The LR is exact for leaf helpers (memcpy, the memset wrapper); a non-leaf caller frame is not unwound."""
    ctx = row['ctx_' + kind]
    if ctx:
        return 'hle_io'
    pc, lr = row['pc_' + kind], row['lr_' + kind]
    first = owner(link.obj(pc))
    if first == 'libc':
        caller = owner(link.obj(lr))
        return caller if caller != 'libc' else 'libc'
    return first
