#!/usr/bin/env python3
"""Equivalence and regression test for batched git lookups in compile_with_receipt.py and build_nro.py --jobs."""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WRAPPER = ROOT / "scripts" / "t1987" / "compile_with_receipt.py"
BUILD_NRO = ROOT / "build" / "build_nro.py"


def _load_wrapper():
    spec = importlib.util.spec_from_file_location("compile_with_receipt", str(WRAPPER))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _legacy_git_blob_info(repo, resolved_commit, git_path):
    oid = subprocess.check_output(
        ["git", "-C", str(repo), "rev-parse", "--verify", f"{resolved_commit}:{git_path}"],
        text=True,
    ).strip()
    data = subprocess.check_output(
        ["git", "-C", str(repo), "show", f"{resolved_commit}:{git_path}"],
    )
    return oid, hashlib.sha256(data).hexdigest()


def _git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True).strip()


def test_receipt_equivalence():
    mod = _load_wrapper()
    with tempfile.TemporaryDirectory(prefix="t3926-receipt-") as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        repo.mkdir()
        _git(repo, "init")
        _git(repo, "config", "core.autocrlf", "false")
        _git(repo, "config", "user.name", "T3926 Test")
        _git(repo, "config", "user.email", "t3926@example.invalid")

        # Include edge cases: empty file, no trailing newline, binary bytes, spaces in name, deep subdir.
        files = {
            "src/unit.c": b"int unit_fn(void) { return 42; }\n",
            "include/alias.h": b"#define ALIAS_VAL 1\n",
            "include/empty.h": b"",
            "include/no_nl.h": b"#define NO_NL 7",
            "include/sub/raw_bytes.h": b"// \xff\xfe\x00comment\n#define RAW 3\n",
            "include/with space.h": b"#define SPACE_HDR 9\n",
            **{f"include/extra_{i:02d}.h": b"#define SHARED_BLOB 1\n" if i % 2 == 0 else f"#define EXTRA_{i} {i}\n".encode() for i in range(10)},
        }
        for rel, payload in files.items():
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(payload)

        _git(repo, "add", ".")
        _git(repo, "commit", "-m", "fixture")
        commit = _git(repo, "rev-parse", "HEAD")

        ext_hdr = tmp_path / "external.h"
        ext_hdr.write_text("#define EXT 1\n", encoding="utf-8")

        obj_path = tmp_path / "out" / "unit.o"
        dep_path = tmp_path / "out" / "unit.d"
        rec_path = tmp_path / "out" / "unit.receipt.json"
        mock_cc = tmp_path / "mock_cc.py"
        mock_cc.write_text(
            "import pathlib, sys\n"
            "args = sys.argv[1:]\n"
            "if args == ['--version']:\n"
            "    print('mock-cc 1.0')\n"
            "    raise SystemExit(0)\n"
            "out_o = pathlib.Path(args[args.index('-o') + 1])\n"
            "dep_f = pathlib.Path(args[args.index('-MF') + 1])\n"
            "deps = args[args.index('-MD') + 1 : args.index('-MF')]\n"
            "out_o.parent.mkdir(parents=True, exist_ok=True)\n"
            "out_o.write_bytes(b'ELFOBJ')\n"
            "escaped = [p.replace(' ', '\\\\ ') for p in deps]\n"
            "dep_f.write_text(f'{out_o}: ' + ' \\\\\\n  '.join(escaped) + '\\n', encoding='utf-8')\n",
            encoding="utf-8",
        )

        # Depfile intentionally lists: source file, pre-passed alias.h (overlap), duplicates,
        # edge-case repo headers, and an external header outside repo root.
        dep_inputs = [
            str(repo / "src/unit.c"),
            str(repo / "include/alias.h"),
            str(repo / "include/empty.h"),
            str(repo / "include/no_nl.h"),
            str(repo / "include/no_nl.h"),
            str(repo / "include/sub/raw_bytes.h"),
            str(repo / "include/with space.h"),
            *[str(repo / f"include/extra_{i:02d}.h") for i in range(10)],
            str(ext_hdr),
        ]
        compile_cmd = [
            sys.executable,
            str(mock_cc),
            "-MD",
            *dep_inputs,
            "-MF",
            str(dep_path),
            "-c",
            str(repo / "src/unit.c"),
            "-o",
            str(obj_path),
        ]

        receipt, rc, _, stderr = mod.compile_with_receipt(
            object_path=str(obj_path),
            receipt_path=str(rec_path),
            command=compile_cmd,
            source_repo=str(repo),
            source_commit=commit,
            sources=[("src/unit.c", str(repo / "src/unit.c"))],
            headers=[("include/alias.h", str(repo / "include/alias.h"))],
            depfile=str(dep_path),
            depfile_repo_root=str(repo),
            toolchain_version="mock-cc 1.0",
        )
        assert rc == 0, stderr
        assert receipt["receipt_digest_sha256"] == mod.compute_receipt_digest(receipt)

        # Verify exact git_path ordering, deduplication, and equivalence with legacy rev-parse + show.
        expected_hdr_paths = [
            "include/alias.h",
            "include/empty.h",
            "include/no_nl.h",
            "include/sub/raw_bytes.h",
            "include/with space.h",
            *[f"include/extra_{i:02d}.h" for i in range(10)],
        ]
        assert [h["git_path"] for h in receipt["headers"]] == expected_hdr_paths

        for entry in receipt["sources"] + receipt["headers"]:
            assert entry["origin"] == "git"
            leg_oid, leg_sha = _legacy_git_blob_info(repo, commit, entry["git_path"])
            assert entry["git_blob_oid"] == leg_oid
            assert entry["git_blob_sha256"] == leg_sha
            assert entry["sha256_before"] == leg_sha
            assert entry["sha256_after"] == leg_sha

        # Verify external header stayed in headers_discovered but was not added as a git header.
        assert os.path.abspath(str(ext_hdr)) in receipt["depfile"]["headers_discovered"]
        assert not any(h["local_path"] == os.path.abspath(str(ext_hdr)) for h in receipt["headers"])

        # Compare full receipt structure & receipt_digest_sha256 against legacy integration/me1 implementation if reachable.
        legacy_src = subprocess.run(
            ["git", "-C", str(ROOT), "show", "integration/me1:scripts/t1987/compile_with_receipt.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        if legacy_src.returncode == 0 and legacy_src.stdout.strip():
            legacy_script = tmp_path / "legacy_compile_with_receipt.py"
            legacy_script.write_text(legacy_src.stdout, encoding="utf-8")
            leg_spec = importlib.util.spec_from_file_location("legacy_cwr", str(legacy_script))
            leg_mod = importlib.util.module_from_spec(leg_spec)
            leg_spec.loader.exec_module(leg_mod)
            leg_rec_path = tmp_path / "out" / "unit.legacy.receipt.json"
            leg_receipt, leg_rc, _, leg_err = leg_mod.compile_with_receipt(
                object_path=str(obj_path),
                receipt_path=str(leg_rec_path),
                command=compile_cmd,
                source_repo=str(repo),
                source_commit=commit,
                sources=[("src/unit.c", str(repo / "src/unit.c"))],
                headers=[("include/alias.h", str(repo / "include/alias.h"))],
                depfile=str(dep_path),
                depfile_repo_root=str(repo),
                toolchain_version="mock-cc 1.0",
            )
            assert leg_rc == 0, leg_err
            norm_new = dict(receipt)
            for k in ("started_utc", "finished_utc", "duration_s"):
                norm_new[k] = leg_receipt[k]
            norm_new["receipt_digest_sha256"] = mod.compute_receipt_digest(norm_new)
            assert norm_new == leg_receipt
            assert norm_new["receipt_digest_sha256"] == leg_receipt["receipt_digest_sha256"]

        # Verify missing blob raises ValueError as before.
        try:
            mod._git_blob_info_batch(str(repo), commit, ["include/empty.h", "include/does_not_exist.h"])
        except ValueError as exc:
            assert "missing blob include/does_not_exist.h" in str(exc)
        else:
            raise AssertionError("expected ValueError for missing blob")


def test_build_nro_jobs_flag():
    proc = subprocess.run(
        [sys.executable, str(BUILD_NRO), "--help"],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    assert "--jobs" in proc.stdout
    src = BUILD_NRO.read_text(encoding="utf-8")
    assert "'-j3'" not in src
    assert "default=12" in src


if __name__ == "__main__":
    test_receipt_equivalence()
    test_build_nro_jobs_flag()
    print("PASS: test_compile_with_receipt_batch")
