#!/usr/bin/env python3
"""Replace only the generated binary search with an immutable 64-bit hash index.

Sorted exported rows, all diagnostic code and the lookup ABI remain unchanged.
The build option is frozen in this translation unit; there is no runtime selector.
"""
import re
import sys

SEARCH = """    size_t lo = 0, hi = recomp_dispatch_count;
    while (lo < hi) {
        size_t mid = (lo + hi) / 2;
        if (recomp_dispatch_rows[mid].guest_addr < rip)
            lo = mid + 1;
        else
            hi = mid;
    }
    if (lo < recomp_dispatch_count && recomp_dispatch_rows[lo].guest_addr == rip)
        return (void *)recomp_dispatch_rows[lo].fn;
    return 0;"""
ROW = re.compile(r"\{ 0x([0-9a-fA-F]+)ull, \(void \(\*\)\(void\)\)(_fn_0x[0-9a-fA-F]+) \},")
MASK64 = (1 << 64) - 1

def mix(key):
    key ^= key >> 33
    key = (key * 0xff51afd7ed558ccd) & MASK64
    key ^= key >> 33
    key = (key * 0xc4ceb9fe1a85ec53) & MASK64
    return key ^ (key >> 33)

def index(keys):
    if not keys or len(keys) >= (1 << 32):
        raise ValueError("unsupported hash row count")
    if keys != sorted(set(keys)) or any(not 0 <= k <= MASK64 for k in keys):
        raise ValueError("expected unique sorted uint64 addresses")
    capacity = 1 << (2 * len(keys) - 1).bit_length()
    slots = [0] * capacity
    probes = []
    for row, key in enumerate(keys):
        slot = mix(key) & (capacity - 1)
        probe = 1
        while slots[slot]:
            slot = (slot + 1) & (capacity - 1)
            probe += 1
        slots[slot] = row + 1
        probes.append(probe)
    return slots, probes

def transform(source):
    if source.count(SEARCH) != 1 or source.count('const dispatch_row recomp_dispatch_rows[] = {') != 1:
        raise ValueError("unknown or already transformed dispatch lookup")
    head, tail = source.split('const dispatch_row recomp_dispatch_rows[] = {', 1)
    rows, rest = tail.split('};', 1)
    matches = list(ROW.finditer(rows))
    if ROW.sub('', rows).strip():
        raise ValueError("unknown dispatch row syntax")
    keys = [int(m[1], 16) for m in matches]
    slots, _ = index(keys)
    capacity = len(slots)
    table = ["/* Immutable hash index: row+1; zero is empty, including for guest RIP zero. */",
             "static const uint32_t recomp_dispatch_hash_slots[] = {"]
    for i in range(0, capacity, 16):
        table.append('    ' + ', '.join(str(x) for x in slots[i:i+16]) + ',')
    table += ['};', 'static inline uint64_t recomp_dispatch_hash(uint64_t key) {',
              '    key ^= key >> 33;', '    key *= UINT64_C(0xff51afd7ed558ccd);',
              '    key ^= key >> 33;', '    key *= UINT64_C(0xc4ceb9fe1a85ec53);',
              '    return key ^ (key >> 33);', '}', '']
    anchor = '/* Binary search: guest RIP -> host function, 0 when absent.'
    if source.count(anchor) != 1:
        raise ValueError("missing lookup insertion anchor")
    source = source.replace(anchor, '\n'.join(table) + '\n/* Hash search: guest RIP -> host function, 0 when absent.')
    lookup = """    size_t slot = (size_t)recomp_dispatch_hash(rip) & MASK;
    for (;;) {
        uint32_t row_plus_one = recomp_dispatch_hash_slots[slot];
        if (!row_plus_one)
            return 0;
        const dispatch_row *row = &recomp_dispatch_rows[row_plus_one - 1];
        if (row->guest_addr == rip)
            return (void *)row->fn;
        slot = (slot + 1) & MASK;
    }""".replace('MASK', str(capacity - 1) + 'u')
    return source.replace(SEARCH, lookup)

if __name__ == '__main__':
    try:
        sys.stdout.write(transform(sys.stdin.read()))
    except ValueError as error:
        raise SystemExit(str(error))
