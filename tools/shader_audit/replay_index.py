"""Index program references in ME1FRAME PM4, adapting framecap_gcn_probe.c.

This is conservative: every program assigned by SET_SH_REG is included, even
without a draw. Indirect buffers are followed with bounds/depth limits. Missing
programs or unsupported register-load opcodes are errors, never silent coverage.
Only code/header reads are needed; the whole captured RAM is not scanned.
"""
import argparse
import collections
import hashlib
import json
from pathlib import Path
import struct

PGM = {0x2c08: "PS", 0x2c48: "VS", 0x2c88: "GS", 0x2cc8: "ES",
       0x2d08: "HS", 0x2d48: "LS", 0x2e0c: "CS"}


def index(path):
    with path.open("rb") as f:
        size = path.stat().st_size
        def rd(pos, n):
            if pos < 0 or n < 0 or pos + n > size:
                raise ValueError("read outside capture")
            f.seek(pos)
            b = f.read(n)
            if len(b) != n:
                raise ValueError("short capture read")
            return b
        head = rd(0, 24)
        if head[:8] != b"ME1FRAME":
            raise ValueError("not ME1FRAME")
        version, ns, nr, reserved = struct.unpack_from("<IIII", head, 8)
        if version != 1 or reserved or ns > (size-24)//32:
            raise ValueError("invalid header")
        submits = [struct.unpack("<QQQQ", rd(24 + 32*i, 32)) for i in range(ns)]
        ranges, pos = [], 24 + ns * 32
        for i in range(nr):
            addr, n = struct.unpack("<QQ", rd(pos, 16))
            pos += 16
            if n > size - pos and i != nr - 1:
                raise ValueError("truncated nonfinal range")
            n = min(n, size - pos)
            ranges.append((addr, n, pos))
            pos += n
        if pos != size:
            raise ValueError("trailing capture bytes")
        def guest(addr, n):
            for base, length, offset in ranges:
                if base <= addr and addr + n <= base + length:
                    return rd(offset + addr-base, n)
            raise ValueError(f"uncaptured address {addr:x}+{n:x}")
        regs, refs, errors, ops = {}, {}, [], collections.Counter()
        addresses = set()
        def program(stage, addr):
            if not addr or (stage, addr) in addresses:
                return
            addresses.add((stage, addr))
            try:
                h, offset = struct.unpack("<II", guest(addr, 8))
                if h != 0xBEEB03FF:
                    raise ValueError("program has no binary-info header")
                foot = guest(addr + (offset + 1)*8, 24)
                if foot[:7] != b"OrbShdr":
                    raise ValueError("program has no OrbShdr footer")
                word = struct.unpack_from("<I", foot, 8)[0]
                length, typ = word >> 8, (word >> 2) & 15
                if length < 8 or length % 4 or length > (offset+1)*8:
                    raise ValueError("invalid program length")
                sha = hashlib.sha256(guest(addr, length)).hexdigest()
                key = (typ, sha)
                refs[key] = dict(type=typ, sha256=sha, stage=stage, length=length,
                                 footer_hash=f"{struct.unpack_from('<Q', foot, 16)[0]:016x}", address=addr)
            except ValueError as e:
                errors.append(dict(stage=stage, address=addr, error=str(e)))
        def pm4(addr, n, depth=0):
            if depth > 16 or n > 16*1024*1024 or n % 4:
                raise ValueError("invalid command buffer extent/depth")
            words = struct.unpack("<" + "I"*(n//4), guest(addr,n))
            i = 0
            while i < len(words):
                h = words[i]
                if h >> 30 == 2:
                    i += 1
                    continue
                if h >> 30 != 3:
                    raise ValueError("invalid PM4 packet")
                count, op = ((h >> 16) & 0x3fff)+1, (h >> 8) & 255
                if i+count >= len(words):
                    raise ValueError("truncated PM4 packet")
                w = words[i+1:i+count+1]
                ops[f"{op:02x}"] += 1
                if op in (0x76, 0x9b) and count >= 2:  # SET_SH_REG, SET_SH_REG_INDEX
                    base = 0x2c00 + (w[0] & 0xffff)
                    for j,v in enumerate(w[1:]):
                        regs[base+j] = v
                    for reg, stage in PGM.items():
                        if base <= reg < base+count-1 or base <= reg+1 < base+count-1:
                            address = (regs.get(reg,0) | ((regs.get(reg+1,0)&255)<<32)) << 8
                            program(stage, address)
                elif op in (0x3f, 0x33):
                    if len(w) < 3:
                        raise ValueError("short indirect buffer packet")
                    pm4(w[0] | ((w[1]&0xffff)<<32), (w[2]&0xfffff)*4, depth+1)
                elif op in (0x5f, 0x63):
                    raise ValueError("unsupported SH register load")
                i += count+1
        for dcb, dbytes, ccb, cbytes in submits:
            for addr,n in [(dcb,dbytes), (ccb,cbytes)]:
                if n:
                    try:
                        pm4(addr,n)
                    except ValueError as e:
                        errors.append(dict(error=str(e), command_buffer=addr))
        return dict(path=str(path.resolve()), size=size, programs=list(refs.values()),
                    errors=errors, opcodes=dict(ops))


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--inventory", type=Path, required=True)
    p.add_argument("--captures", type=Path, nargs="+", required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    paths = sorted(set(p.resolve() for root in args.captures for p in root.rglob("*.me1cap")))
    captures = [index(path) for path in paths]
    keys = {(r["type"],r["sha256"]) for c in captures for r in c["programs"]}
    hashes = {r["footer_hash"] for c in captures for r in c["programs"]}
    inv = json.loads(args.inventory.read_text())
    for row in inv["programs"]:
        row["referenced_in_replay"] = (row["type"], row["sha256"]) in keys
        row["footer_hash_referenced_in_replay"] = any(s["footer_hash"] in hashes for s in row["sources"])
    inv["replay_references"] = captures
    inv["summary"].update(replay_references=len(keys),
        referenced=sum(r["referenced_in_replay"] for r in inv["programs"]),
        unreferenced=sum(not r["referenced_in_replay"] for r in inv["programs"]),
        replay_reference_errors=sum(len(c["errors"]) for c in captures))
    args.out.write_text(json.dumps(inv, indent=1))
    print(json.dumps(inv["summary"]))


if __name__ == "__main__":
    main()
