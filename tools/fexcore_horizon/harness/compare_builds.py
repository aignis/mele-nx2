#!/usr/bin/env python3
"""Compare two harness ELFs by loadable segment and explain the differences.

usage: compare_builds.py A.elf B.elf [--src-a DIR --src-b DIR]
Prints, per PT_LOAD segment, size and whether the bytes are identical; for differing segments the number of differing
bytes and the distinct differing printable strings (usually embedded source paths). With --src-a/--src-b it also diffs
the FEXCore/FEXHeaderUtils/CodeEmitter/Horizon trees of the two builds.
"""
import hashlib
import os
import re
import struct
import subprocess
import sys


def load_segments(path):
    data = open(path, "rb").read()
    assert data[:4] == b"\x7fELF" and data[4] == 2
    e_phoff, = struct.unpack_from("<Q", data, 0x20)
    e_phentsize, e_phnum = struct.unpack_from("<HH", data, 0x36)
    segs = []
    for i in range(e_phnum):
        p_type, p_flags, p_offset, p_vaddr, _pa, p_filesz, p_memsz, _al = struct.unpack_from(
            "<IIQQQQQQ", data, e_phoff + i * e_phentsize)
        if p_type == 1:
            segs.append((p_vaddr, p_flags, p_filesz, p_memsz, data[p_offset:p_offset + p_filesz]))
    return data, segs


def strings_at(buf, offs):
    out = set()
    for o in offs:
        s = o
        while s > 0 and 32 <= buf[s - 1] < 127:
            s -= 1
        e = o
        while e < len(buf) and 32 <= buf[e] < 127:
            e += 1
        if e - s >= 4:
            out.add(buf[s:e].decode("ascii", "replace"))
    return out


def main():
    a, b = sys.argv[1], sys.argv[2]
    da, sa = load_segments(a)
    db, sb = load_segments(b)
    print("A %s %d bytes sha256=%s" % (a, len(da), hashlib.sha256(da).hexdigest()[:16]))
    print("B %s %d bytes sha256=%s" % (b, len(db), hashlib.sha256(db).hexdigest()[:16]))
    print("PT_LOAD count A=%d B=%d" % (len(sa), len(sb)))
    for i, (x, y) in enumerate(zip(sa, sb)):
        flags = "".join(c if x[1] & m else "-" for c, m in (("R", 4), ("W", 2), ("X", 1)))
        same = x[4] == y[4]
        print("seg %d vaddr=0x%x flags=%s filesz A=%d B=%d memsz A=%d B=%d identical=%s" % (
            i, x[0], flags, x[2], y[2], x[3], y[3], same))
        if not same and len(x[4]) == len(y[4]):
            offs = [k for k in range(len(x[4])) if x[4][k] != y[4][k]]
            print("   differing bytes: %d" % len(offs))
            sx = strings_at(x[4], offs)
            sy = strings_at(y[4], offs)
            for s in sorted(sx)[:6]:
                print("   A string: %s" % s[:140])
            for s in sorted(sy)[:6]:
                print("   B string: %s" % s[:140])
            nonstr = [k for k in offs if not (32 <= x[4][k] < 127 and 32 <= y[4][k] < 127)]
            print("   differing bytes outside printable-string context: %d" % len(nonstr))
    if "--src-a" in sys.argv and "--src-b" in sys.argv:
        ra = sys.argv[sys.argv.index("--src-a") + 1]
        rb = sys.argv[sys.argv.index("--src-b") + 1]
        for d in ("FEXCore", "FEXHeaderUtils", "CodeEmitter", "Horizon"):
            pa, pb = os.path.join(ra, d), os.path.join(rb, d)
            if not (os.path.isdir(pa) and os.path.isdir(pb)):
                print("src %s: missing in one side" % d)
                continue
            r = subprocess.run(["diff", "-rq", pa, pb], capture_output=True, text=True)
            lines = [l for l in r.stdout.splitlines() if l]
            print("src %s: %s" % (d, "identical" if not lines else "%d differences: %s" % (len(lines), "; ".join(lines[:4]))))


main()
