"""Read-only WSL inventory. Does not invoke make, compiler, linker or converter."""
import argparse
import hashlib
import json
from pathlib import Path


def inventory(stage):
    cache = {}
    def check(path, expected=None):
        path = Path(path)
        key = str(path)
        if key not in cache:
            if path.is_file():
                h = hashlib.sha256()
                with path.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
                        h.update(chunk)
                cache[key] = dict(path=key, bytes=path.stat().st_size, sha256=h.hexdigest())
            else:
                cache[key] = dict(path=key, missing=True)
        row = dict(cache[key])
        if expected:
            row["expected_sha256"] = expected
            row["match"] = row.get("sha256") == expected
        return row
    load = lambda name: json.loads((stage / name).read_text())
    build, prov, link = [load(n) for n in ("build-manifest.json", "compile-provenance.json", "link-manifest.json")]
    result = dict(status="INVENTORY_ONLY_REVIEW_REQUIRED_NO_BUILD", stage=str(stage))
    result["sources"] = [check(stage / "sources" / rel, sha) for rel, sha in build["sources"].items()]
    result["linked_inputs"] = [check(Path(path) if Path(path).is_absolute() else Path(link["cwd"]) / path, meta["sha256"]) for path, meta in link["before"]["files"].items()]
    tools = dict(prov["tools"])
    tools.update(link["tools"])
    for key in ("linker", "backend_linker"):
        tools[link[key]["path"]] = link[key]
    result["tools"] = [check(path, meta["sha256"]) for path, meta in tools.items()]
    prefix = "/mnt/v/masseffect/me1-sw2/out/wt-job-memory/"
    result["archived_make_dependencies"] = []
    for path, sha in prov["actual_make_dependencies"].items():
        archived = stage / "sources" / path[len(prefix):] if path.startswith(prefix) else Path(path)
        result["archived_make_dependencies"].append(check(archived, sha))
    result["additional_tools"] = [check(p) for p in (
        "/opt/devkitpro/libounce/switch2_rules", "/opt/devkitpro/libnx/switch.specs",
        "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf", "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump",
        "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm",
        "/mnt/v/masseffect/me1-sw2/out/e2-link-verifier/verify.py")]
    result["artifacts"] = [check(stage / p) for p in (
        "build-manifest.json", "compile-provenance.json", "link-manifest.json", "policy.json", "corpus.rsp", "final.map", "plan.map",
        "candidate.elf", "candidate-nx2.elf", "candidate.nacp", "postlink.json", "static-checks.json", "review-manifest.json",
        "delivery/switch/ME1-STALL-276b82de35b6b6dc.nro", "objects/lift_threads.o", "objects/lift_threads.d",
        "sources/runtime/switch/Makefile.runtime-lift")]
    result["summary"] = {}
    for section, rows in list(result.items()):
        if not isinstance(rows, list):
            continue
        result["summary"][section] = dict(count=len(rows), missing=sum(bool(r.get("missing")) for r in rows), mismatch=sum(r.get("match") is False for r in rows))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    a = p.parse_args()
    result = inventory(a.stage)
    a.output.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps(result["summary"], indent=2))
