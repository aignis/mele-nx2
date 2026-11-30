"""Strict, versioned PM4 submit-content signature for T886 (offline only)."""
import hashlib
import json
import struct
from pm4_dump import OPS

VERSION = "t892-pm4-content-v2"
RULES = ("Ignore only the external DCB/CCB storage address; hash its exact bytes and position.",
         "Preserve every packet header bit, payload word, NOP and type-2 padding word.",
         "Preserve embedded addresses, register values, markers and synchronization data.",
         "Reject unsupported packets, bad lengths, unaligned input and unreadable buffers.")
# Payload sizes from pm4_dump.py and shadPS4 pm4_cmds.h (see corpus.json).
# External resources are retained as addresses, never dereferenced.
EXACT = {0x12: 1, 0x15: 4, 0x28: 2, 0x2a: 1, 0x2d: 2, 0x2f: 1,
         0x35: 4,
         # shadPS4 video_core/amdgpu/pm4_cmds.h fixed payload layouts.
         0x27: 5,  # PM4CmdDrawIndex2
         0x3c: 6,  # PM4CmdWaitRegMem
         0x46: 1,  # PM4CmdEventWrite: observed no-address form only
         0x47: 5,  # PM4CmdEventWriteEop
         0x48: 4,  # PM4CmdEventWriteEos
         0x50: 6,  # PM4DmaData
         0x58: 6} # PM4CmdAcquireMem
REGS = {0x68, 0x69, 0x76, 0x79}

class Rejected(ValueError):
    pass


def decode(data):
    if not isinstance(data, bytes) or len(data) % 4:
        raise Rejected("buffer must be immutable bytes aligned to dwords")
    words = struct.unpack('<%dI' % (len(data)//4), data)
    packets = []
    i = 0
    while i < len(words):
        h = words[i]
        kind = h >> 30
        if kind == 2:
            packets.append(dict(offset=i*4, type=2, dwords=1, header=h))
            i += 1
            continue
        if kind != 3:
            raise Rejected(f"offset {i*4}: unsupported packet type {kind}")
        op = (h >> 8) & 255
        n = ((h >> 16) & 16383) + 1
        if i+1+n > len(words):
            raise Rejected(f"offset {i*4}: truncated {OPS.get(op, hex(op))}")
        b = words[i+1:i+1+n]
        if op not in EXACT and op not in REGS and op != 0x10:
            raise Rejected(f"offset {i*4}: unsupported {OPS.get(op, hex(op))}; no signature")
        if (op in EXACT and n != EXACT[op]) or (op in REGS and n < 2):
            raise Rejected(f"offset {i*4}: invalid {OPS[op]} payload length {n}")
        # Zpass/pipeline/streamout statistics require the address-bearing
        # EVENT_WRITE form, not the one-word form supported here.
        if op == 0x46 and ((b[0] >> 8) & 15) not in (0, 4, 7):
            raise Rejected(f"offset {i*4}: unsupported EVENT_WRITE index/form")
        item = dict(offset=i*4, type=3, opcode=op, name=OPS[op],
                    dwords=n+1, header=h, payload=list(b))
        if op == 0x15:
            item['work'] = dict(kind='dispatch', groups=list(b[:3]), initiator=b[3])
        elif op == 0x2d:
            item['work'] = dict(kind='draw_auto', count=b[0], initiator=b[1])
        elif op == 0x27:
            item['work'] = dict(kind='draw_index', maximum=b[0],
                                index_address=b[1] | (b[2] << 32),
                                count=b[3], initiator=b[4])
        elif op == 0x35:
            item['work'] = dict(kind='draw_index_offset', maximum=b[0], offset=b[1],
                                count=b[2], initiator=b[3])
        packets.append(item)
        i += n+1
    return packets


def signature(submits):
    """Ordered submits: each is ordered [{lane, address, size, data}, ...].

    address is metadata only. size is bytes; data must be the complete immutable
    snapshot, including zero-length buffers. Caller must supply DCB and CCB in
    API array order, even when CCB is empty. No memory reader or guest execution.
    """
    canonical = []
    packet_count = 0
    work = []
    for si, buffers in enumerate(submits):
        entry = []
        for bi, buf in enumerate(buffers):
            if buf['lane'] not in ('DCB', 'CCB'):
                raise Rejected('unknown lane')
            data = buf['data']
            if not isinstance(buf['size'], int) or buf['size'] < 0 or not isinstance(data, bytes) or len(data) != buf['size']:
                raise Rejected(f'submit {si} buffer {bi}: incomplete snapshot')
            try:
                packets = decode(data)
            except Rejected as e:
                raise Rejected(f'submit {si} buffer {bi}: {e}') from e
            packet_count += len(packets)
            work.extend(dict(submit=si, buffer=bi, offset=x['offset'], **x['work'])
                        for x in packets if 'work' in x)
            entry.append(dict(lane=buf['lane'], size=buf['size'], packets=packets))
        canonical.append(entry)
    encoded = json.dumps(dict(version=VERSION, submits=canonical), sort_keys=True,
                         separators=(',', ':')).encode()
    return dict(version=VERSION, sha256=hashlib.sha256(encoded).hexdigest(),
                packets=packet_count, work=work, submits=canonical, rules=RULES)
