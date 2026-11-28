"""Offline HOST_SAMPLE counts; never CPU time or evidence of waiting."""
import argparse
from bisect import bisect_right
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
from symbolize_arm64 import read_elf_symbols

FIELDS = re.compile(r"([A-Za-z_][A-Za-z_0-9]*)=([^\s]+)")
GUEST = re.compile(r"_fn_0x[0-9a-fA-F]+$")
def sha256(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""): h.update(chunk)
    return h.hexdigest()

class Resolver:
    def __init__(self, path):
        sections, tables, self.symbol_digest = read_elf_symbols(path)
        self.ranges = []
        for syms, strings in tables:
            for off, info, other, index, value, size in struct.iter_unpack("<IBBHQQ", syms):
                if not off or not 0 < index < len(sections): continue
                sec = sections[index]
                if not sec[2] & 4: continue
                if off >= len(strings): raise ValueError("invalid symbol name")
                end = strings.find(b"\0", off)
                if end < 0: raise ValueError("unterminated symbol name")
                name = strings[off:end].decode("utf8", "replace")
                # Interior L_* / mapping symbols never delimit a containing function.
                if name.startswith(("L_", "$")): continue
                if info & 15 != 2 and not GUEST.fullmatch(name): continue
                if not sec[3] <= value < sec[3] + sec[5]: continue
                self.ranges.append([value, size, sec[3]+sec[5], index, name])
        self.ranges.sort(key=lambda x: (x[0], not bool(GUEST.fullmatch(x[4])), x[4]))
        # Prefer a lifted function to a same-address alias.
        unique = {}
        for row in self.ranges: unique.setdefault(row[0], row)
        self.ranges = list(unique.values())
        self.starts = [x[0] for x in self.ranges]
        next_start = {}
        for row in reversed(self.ranges):
            following = next_start.get(row[3], row[2])
            size = row[1]
            row[1] = min(row[0]+size, row[2]) if size else min(following, row[2])
            if following != row[0]: next_start[row[3]] = row[0]
    def resolve(self, pc):
        i = bisect_right(self.starts, pc)-1
        if i < 0: return None
        start, end, section_end, index, name = self.ranges[i]
        if not start <= pc < end: return None
        return name

def analyze(log, elf, expected_sha256, main_tid, load_bias, bias_evidence, hle_symbols=()):
    actual = sha256(elf)
    if actual != expected_sha256.lower(): raise ValueError("ELF SHA256 mismatch")
    text = Path(log).read_text(errors="replace")
    roles = set()
    for line in text.splitlines():
        if "T84_ROLE " in line:
            f = dict(FIELDS.findall(line))
            if f.get("role") == "guest" and f.get("slot") == "-1":
                roles.add(int(f["tid"], 0))
    if roles != {main_tid}: raise ValueError("principal TID not uniquely accredited by T84_ROLE guest slot=-1")
    resolver = Resolver(elf)
    rejected, categories, functions = Counter(), Counter(), Counter()
    total = accepted = 0
    records = []
    for line_no, line in enumerate(text.splitlines(), 1):
        if "HOST_SAMPLE " not in line: continue
        total += 1
        f = dict(FIELDS.findall(line))
        try:
            if "tid" not in f:
                rejected["missing_tid"] += 1; continue
            if int(f["tid"], 0) != main_tid:
                rejected["other_tid"] += 1; continue
            if "slot" in f and int(f["slot"], 0) != -1:
                rejected["conflicting_slot"] += 1; continue
            pc = int(f["host_pc"], 0)
            if not 0 <= pc < 2**64 or pc % 4: raise ValueError()
        except (ValueError, KeyError):
            rejected["malformed"] += 1; continue
        accepted += 1
        elf_pc = pc-load_bias
        name = resolver.resolve(elf_pc)
        category = ("guest" if GUEST.fullmatch(name or "") else
                    "HLE" if name in hle_symbols else "host") if name else "unknown"
        categories[category] += 1
        if name: functions[(category, name)] += 1
        records.append(dict(line=line_no, pc=hex(pc), elf_pc=hex(elf_pc),
                            function=name, category=category))
    known = accepted-categories["unknown"]
    return dict(schema=1, metric="wall_sample_count", elf=str(Path(elf).resolve()),
                elf_sha256=actual, symbol_tables_sha256=resolver.symbol_digest,
                log_sha256=sha256(log), main_tid=main_tid, tid_evidence="T84_ROLE guest slot=-1",
                load_bias=hex(load_bias), load_bias_evidence=bias_evidence,
                hle_symbols=sorted(hle_symbols), total=total, accepted=accepted,
                rejected=dict(rejected), unknown=categories["unknown"],
                resolved=known, coverage=known/accepted if accepted else None,
                coverage_denominator="accepted main-thread samples",
                categories={k:categories[k] for k in ("guest","HLE","host","unknown")},
                functions=[dict(category=k[0], function=k[1], samples=v)
                           for k,v in functions.most_common()], records=records,
                limitations=["Wall samples are not CPU time or speedup.",
                             "Symbol categories describe code ownership, not waiting.",
                             "Unlisted HLE symbols are counted as host.",
                             "Unsymbolized shared libraries remain unknown."])

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--log", type=Path, required=True)
    p.add_argument("--elf", type=Path, required=True)
    p.add_argument("--elf-sha256", required=True)
    p.add_argument("--main-tid", type=lambda x:int(x,0), required=True)
    p.add_argument("--load-bias", type=lambda x:int(x,0), required=True,
                   help="runtime PC minus ELF virtual address; not guest arena base")
    p.add_argument("--bias-evidence", required=True, help="mapping/anchor source for this run")
    p.add_argument("--hle-symbols", type=Path, help="explicit exact symbol names, one per line")
    a = p.parse_args()
    hle = set(a.hle_symbols.read_text().split()) if a.hle_symbols else set()
    try: result = analyze(a.log,a.elf,a.elf_sha256,a.main_tid,a.load_bias,a.bias_evidence,hle)
    except (ValueError,OSError,struct.error) as e: p.exit(1,str(e)+"\n")
    print(json.dumps(result, indent=2))
if __name__ == "__main__": main()
