#!/usr/bin/env python3
"""Build the local gcn_shader serialization package consumed by the replay renderer.

The T203 raw SPIR-V corpus is intentionally rejected: it has synthetic state and cannot
provide the resource-specialization contract required by gcn_shader_is_compatible().
The input JSONL is produced by a real-state PC replay exporter and must mark each record
``nro_importable`` and provide a serialized ``blob`` path plus a non-empty ``variant``.
"""
import argparse
import hashlib
import json
import shutil
from pathlib import Path


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--records", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--cache-id", required=True)
    ns = ap.parse_args()
    rows = []
    for line in ns.records.read_text().splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        if not row.get("nro_importable"):
            continue
        for name in ("hw_stage", "sw_stage", "code_sha256", "variant", "blob"):
            value = row.get(name)
            # Stage 0 is the valid pixel-shader enum; do not reject it as
            # false-y while validating an importable record.
            if value is None or value == "":
                raise SystemExit(f"importable record missing {name}: {row.get('i')}")
        code = row["code_sha256"].lower()
        if len(code) != 64 or any(c not in "0123456789abcdef" for c in code):
            raise SystemExit(f"bad code SHA-256: {code}")
        source = Path(row["blob"])
        if not source.is_file():
            raise SystemExit(f"missing serialized shader blob: {source}")
        data = source.read_bytes()
        if not data:
            raise SystemExit(f"empty serialized shader blob: {source}")
        rel = f"blobs/{hashlib.sha256(data).hexdigest()}.gcn"
        rows.append((int(row["hw_stage"]), int(row["sw_stage"]), code, str(row["variant"]), rel, source))
    ns.out.mkdir(parents=True, exist_ok=True)
    (ns.out / "blobs").mkdir(exist_ok=True)
    with (ns.out / "manifest.tsv").open("w", encoding="ascii", newline="\n") as out:
        out.write("ME1_SHADER_PACKAGE_V1\n")
        out.write(f"cache_id\t{ns.cache_id}\t\t\t\n")
        for hw, sw, code, variant, rel, source in sorted(rows):
            shutil.copyfile(source, ns.out / rel)
            out.write(f"{hw}\t{sw}\t{code}\t{variant}\t{rel}\n")
    print(f"records={len(rows)} package={ns.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
