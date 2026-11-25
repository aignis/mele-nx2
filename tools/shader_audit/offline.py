"""Local-only disk corpus and conservative replay-presence comparison.

Reuse extract.py's record ABI for shader_audit. Inventory identities are stage +
SHA256(code), not the footer hash (which is retained as an alias). No game bytes
or per-program inventory should be committed. See --help.
"""
import argparse
import collections
import hashlib
import json
import mmap
from pathlib import Path
import re
import struct
import subprocess
import tempfile
import shutil
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
from extract import FILES

RECORD = struct.Struct("<IIQIIQ")
STAGES = {0: "PS", 1: "VS", 4: "CS"}


def sha_file(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def programs(data, begin, end, counts):
    # Build the header -> footer index once; avoids O(footers * 8192) search.
    starts = {}
    for match in re.compile(b"\xff\x03\xeb\xbe").finditer(data, begin, end):
        pos = match.start()
        if pos + 8 <= end:
            foot = pos + (struct.unpack_from("<I", data, pos + 4)[0] + 1) * 8
            if foot + 24 <= end:
                starts.setdefault(foot, []).append(pos)
    for match in re.compile(b"OrbShdr").finditer(data, begin, end):
        foot = match.start()
        counts["footers"] += 1
        if foot + 24 > end:
            counts["truncated_footer"] += 1
            continue
        word = struct.unpack_from("<I", data, foot + 8)[0]
        typ, length = (word >> 2) & 15, word >> 8
        candidates = [s for s in starts.get(foot, [])
                      if length >= 8 and length % 4 == 0 and s + length <= foot]
        if len(candidates) != 1:
            counts["invalid_or_ambiguous_header"] += 1
            continue
        start = candidates[0]
        code = data[start:start + length]
        h = struct.unpack_from("<Q", data, foot + 16)[0]
        counts["recovered"] += 1
        yield typ, length, h, start, foot, code


def capture_ranges(data):
    if len(data) < 24 or data[:8] != b"ME1FRAME":
        raise ValueError("not ME1FRAME")
    version, nsub, nr, reserved = struct.unpack_from("<IIII", data, 8)
    if version != 1 or reserved or nsub > (len(data) - 24) // 32:
        raise ValueError("invalid capture header")
    pos = 24 + nsub * 32
    for i in range(nr):
        if pos + 16 > len(data):
            raise ValueError("truncated range header")
        addr, size = struct.unpack_from("<QQ", data, pos)
        pos += 16
        if size > len(data) - pos:
            if i != nr - 1:
                raise ValueError("truncated nonfinal range")
            size = len(data) - pos  # same rule as Capture in the replay
        yield pos, pos + size, addr
        pos += size
    if pos != len(data):
        raise ValueError("trailing capture bytes")


@contextmanager
def local_mapping(path):
    # DrvFS demand paging is very slow for signature scans; copy sequentially first.
    with tempfile.TemporaryFile() as f:
        with path.open("rb") as source:
            shutil.copyfileobj(source, f, 8 * 1024 * 1024)
        f.flush()
        f.seek(0)
        digest = hashlib.file_digest(f, "sha256").hexdigest()
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
            yield data, digest


def inventory(args):
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    rows, identities, files, replay = [], {}, [], set()
    with (out / "shaders.bin").open("wb") as blob:
        for fid, name in enumerate(FILES):
            path = args.assets / name
            counts = collections.Counter()
            with local_mapping(path) as (m, digest_file):
                for typ, length, h, start, foot, code in programs(m, 0, len(m), counts):
                    digest = hashlib.sha256(code).hexdigest()
                    key = (typ, digest)
                    source = dict(file_id=fid, code_offset=start, footer_offset=foot,
                                  footer_version=m[foot + 7], footer_word=struct.unpack_from("<I", m, foot + 8)[0],
                                  footer_hash=f"{h:016x}")
                    if key not in identities:
                        idx = len(rows)
                        identities[key] = idx
                        rows.append(dict(i=idx, type=typ, stage=STAGES.get(typ, "unknown"),
                                         sha256=digest, length=length, sources=[]))
                        blob.write(RECORD.pack(idx, fid, foot, typ, length, h) + code)
                    rows[identities[key]]["sources"].append(source)
            files.append(dict(path=str(path.resolve()), size=path.stat().st_size,
                              sha256=digest_file, counts=dict(counts)))
            print(name, dict(counts), flush=True)
    captures = []
    paths = sorted(set(p.resolve() for root in args.captures for p in root.rglob("*.me1cap")))
    for path in paths:
        counts = collections.Counter()
        keys = set()
        try:
            with local_mapping(path) as (m, digest_file):
                for begin, end, addr in capture_ranges(m):
                    for typ, length, h, start, foot, code in programs(m, begin, end, counts):
                        key = (typ, hashlib.sha256(code).hexdigest())
                        replay.add(key)
                        keys.add((typ, f"{h:016x}", key[1]))
            captures.append(dict(path=str(path), size=path.stat().st_size, sha256=digest_file,
                                 counts=dict(counts), programs=sorted(keys)))
        except (ValueError, OSError) as e:
            captures.append(dict(path=str(path), error=str(e)))
        print("capture", path.name, len(keys), flush=True)
    for row in rows:
        row["present_in_capture_memory"] = (row["type"], row["sha256"]) in replay
        row["variant_status"] = "runtime_state_required"
        row["bytecode_aliases"] = sorted({src["footer_hash"] for src in row["sources"]})
        row["footer_versions"] = sorted({src["footer_version"] for src in row["sources"]})
    aliases = collections.defaultdict(set)
    for row in rows:
        for src in row["sources"]:
            aliases[src["footer_hash"]].add((row["type"], row["sha256"]))
    summary = dict(unique=len(rows), stages=dict(collections.Counter(r["stage"] for r in rows)),
                   occurrences=sum(len(r["sources"]) for r in rows),
                   present=sum(r["present_in_capture_memory"] for r in rows),
                   absent=sum(not r["present_in_capture_memory"] for r in rows),
                   footer_hash_conflicts=sum(len(v) > 1 for v in aliases.values()),
                   captures=len(captures), capture_errors=sum("error" in c for c in captures),
                   replay_unique=len(replay), replay_not_on_disk=len(replay - set(identities)),
                   scope="two Orbis shader caches; capture memory presence does not prove execution")
    (out / "inventory.json").write_text(json.dumps(dict(summary=summary, files=files, captures=captures, programs=rows), indent=1))
    print(json.dumps(summary), flush=True)


def batch(args):
    # Subprocess isolation per batch limits damage from a native translator crash.
    out = args.out
    out.mkdir(parents=True, exist_ok=False)
    batches = []
    with args.corpus.open("rb") as f:
        n = 0
        while hdr := f.read(RECORD.size):
            if len(hdr) != RECORD.size:
                raise ValueError("truncated record")
            idx, fid, foot, typ, length, h = RECORD.unpack(hdr)
            if length > 16 * 1024 * 1024:
                raise ValueError("record too large")
            code = f.read(length)
            if len(code) != length:
                raise ValueError("truncated code")
            if n % args.batch_size == 0:
                path = out / f"batch-{len(batches):04d}"
                path.mkdir()
                batches.append(path)
            with (batches[-1] / "input.bin").open("ab") as dst:
                dst.write(hdr + code)
            n += 1
    def run(path):
        (path / "spv").mkdir()
        with (path / "compiler.log").open("w") as log:
            try:
                r = subprocess.run([str(args.compiler), str(path / "input.bin"), str(path / "results.jsonl"),
                                    "0", str(path / "spv")], stdout=log, stderr=log, timeout=args.timeout)
                return dict(batch=path.name, returncode=r.returncode)
            except subprocess.TimeoutExpired:
                return dict(batch=path.name, timeout=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        outcomes = list(pool.map(run, batches))
    (out / "batches.json").write_text(json.dumps(outcomes, indent=1))
    summarize(args)


def summarize(args):
    out = args.out
    batches = sorted(out.glob("batch-*"))
    outcomes = json.loads((out / "batches.json").read_text())
    n = len(json.loads(args.inventory.read_text())["programs"])
    results, validations = {}, {}
    for path in batches:
        result = path / "results.jsonl"
        if result.exists():
            for line in result.read_text().splitlines():
                row = json.loads(line)
                if "ok" in row:
                    results[row["i"]] = row
        for spv in (path / "spv").glob("*.spv"):
            r = subprocess.run([str(args.validator), "--target-env", "vulkan1.3", str(spv)], capture_output=True, text=True)
            validations[int(spv.stem)] = dict(ok=r.returncode == 0, diagnostic=r.stdout + r.stderr,
                                              sha256=sha_file(spv), path=str(spv))
    inv = json.loads(args.inventory.read_text())
    write_catalog(out, inv, results, validations)
    witness = next((dict(program=r, translation=results[r["i"]], validation=validations[r["i"]])
                    for r in inv["programs"] if not r["present_in_capture_memory"]
                    and results.get(r["i"], {}).get("ok") and validations.get(r["i"], {}).get("ok")), None)
    if not inv["summary"]["captures"] or inv["summary"]["capture_errors"]:
        witness = None
    summary = dict(expected=n, completed=len(results), translated=sum(r["ok"] for r in results.values()),
                   failed=sum(not r["ok"] for r in results.values()), missing=n-len(results),
                   validated=len(validations), valid=sum(v["ok"] for v in validations.values()),
                   invalid=sum(not v["ok"] for v in validations.values()), batches=outcomes,
                   compiler_sha256=sha_file(args.compiler), validator_sha256=sha_file(args.validator),
                   inventory_sha256=sha_file(args.inventory), witness=witness,
                   stages={stage: dict(total=sum(r["stage"]==stage for r in results.values()),
                                       translated=sum(r["stage"]==stage and r["ok"] for r in results.values()))
                           for stage in STAGES.values()})
    (out / "summary.json").write_text(json.dumps(summary, indent=1))
    (out / "validation.json").write_text(json.dumps(validations, indent=1))
    print(json.dumps({k:v for k,v in summary.items() if k not in ("witness", "batches")}))
    if len(results) != n or witness is None or any(r.get("returncode", -1) != 0 for r in outcomes):
        raise SystemExit(1)


def write_catalog(out, inv, results, validations):
    with (out / "validated-programs.jsonl").open("w") as catalog:
        for row in inv["programs"]:
            idx = row["i"]
            if not results.get(idx, {}).get("ok") or not validations.get(idx, {}).get("ok"):
                continue
            catalog.write(json.dumps(dict(i=idx, stage=row["stage"], code_sha256=row["sha256"],
                aliases=sorted({s["footer_hash"] for s in row["sources"]}),
                synthetic_state=results[idx]["log"], spirv=validations[idx],
                artifact_kind="synthetic_compile_probe", nro_importable=False)) + "\n")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="command", required=True)
    i = s.add_parser("inventory")
    i.add_argument("--assets", type=Path, required=True)
    i.add_argument("--captures", type=Path, nargs="*", default=[])
    i.add_argument("--out", type=Path, required=True)
    b = s.add_parser("batch")
    for flag in ("corpus", "inventory", "compiler", "validator", "out"):
        b.add_argument("--" + flag, type=Path, required=True)
    b.add_argument("--jobs", type=int, default=4)
    b.add_argument("--batch-size", type=int, default=1000)
    b.add_argument("--timeout", type=int, default=600)
    report = s.add_parser("report")
    for flag in ("inventory", "compiler", "validator", "out"):
        report.add_argument("--" + flag, type=Path, required=True)
    args = p.parse_args()
    if args.command == "batch" and min(args.jobs, args.batch_size, args.timeout) < 1:
        p.error("batch limits must be positive")
    {"inventory": inventory, "batch": batch, "report": summarize}[args.command](args)


if __name__ == "__main__":
    main()
