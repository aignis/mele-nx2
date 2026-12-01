#!/usr/bin/env python3
"""T1627 (compilacion delta 134): rebase exact 6 hunks of telemetry patch onto
133 effective lift_savedata.c (preserving sceKernelStat and '@'), compile only
lift_savedata.o in /mnt/v/masseffect/build/t134-telemetry/, verify weak sink
and delta purity, and complete out/134-savedata-telemetry/compose-recipe.json.
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

OUT_ROOT = Path("/mnt/v/masseffect/me1-sw2/out")
BASE_133 = OUT_ROOT / "133-savedata-names-prepared"
TEL_OUT = OUT_ROOT / "134-savedata-telemetry"
WORK = Path("/mnt/v/masseffect/build/t134-telemetry")
WORK_SRC = WORK / "source"
WORK_TMP = WORK / "tmp"
BUILD_133_SESS = Path("/home/icasula/e2-t1582-compose133/runtime/switch/build-133-savedata-names-ME1/lift_session.o")
AUDITOR = OUT_ROOT / "isa-candidate-runner/templates/audit.py"

EXPECTED_133_SRC_SHA = "5d3a7d64c669aaa6d024a1ff2ee5bf577abc6fa683e1dd58c70fa68f9e014aa5"
EXPECTED_133_H_SHA = "c585cfe6a357ff218cab19c4654014f4132904ec4c6b60179971a1ed9f205e3b"
EXPECTED_133_PSF_H_SHA = "3a232a7568c6dd3b408ad7d1cf59e30563f45c44a96b98193357f87b20969934"
EXPECTED_HIST_PATCH_SHA = "2540744b3742eadb1734eeaca25ae964e5146ffe8a743eefb4a351d16d9d7b03"
EXPECTED_133_OBJ_SHA = "c71cfb5af275e206d2a47842c34e2128494a799c1def480e0d113fade5204372"
EXPECTED_SESS_OBJ_SHA = "13c0664ecd48b1286894a2891a0d19f8b3595759dcaef0b6c2629f290ba0c770"
EXPECTED_AUDITOR_SHA = "0c40c3f946e7d863f2bb951fa408d0171466e9a19cee81f743f4b6405913984c"

OLD_COMPONENT_LINE = (
    "static int component(const char*p){size_t z=strlen(p);if(!z || z>31 || !strcmp(p,\".\") || !strcmp(p,\"..\"))return 0;"
    "for(;*p;p++)if(!((*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9')||*p=='_'||*p=='-'||*p=='.'))return 0;return 1;}"
)
NEW_COMPONENT_LINE = (
    "static int component(const char*p){size_t z=strlen(p);if(!z || z>31 || !strcmp(p,\".\") || !strcmp(p,\"..\"))return 0;"
    "for(;*p;p++)if(!((*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9')||*p=='@'||*p=='_'||*p=='-'||*p=='.'))return 0;return 1;}"
)

HISTORICAL_FILES = (
    "design.txt",
    "patch.diff",
    "validation.json",
    "RECIPE.txt",
    "receipt.json",
    "review.txt",
    "patch.diff.t1620",
    "RECIPE.txt.t1620",
    "validation.json.t1620",
    "receipt.json.t1620",
    "review-fix.txt",
)


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def dump(path: Path, obj: object) -> None:
    path.write_text(json.dumps(obj, indent=2) + "\n", encoding="utf-8")


def verify_133_manifest() -> tuple[str, dict[str, str]]:
    msha = sha(BASE_133 / "SHA256SUMS")
    entries: dict[str, str] = {}
    for line in (BASE_133 / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        expected, rel = line.split(None, 1)
        assert sha(BASE_133 / rel.lstrip("*")) == expected, f"133 candidate mismatch: {rel}"
        entries[rel] = expected
    return msha, entries


def parse_hunk_changes(diff_text: str) -> list[tuple[list[str], list[str]]]:
    """Return list of (removed_lines, added_lines) per hunk."""
    hunks = re.split(r"(?=^@@ )", diff_text, flags=re.M)[1:]
    out = []
    for hk in hunks:
        rem, add = [], []
        for line in hk.splitlines()[1:]:
            if line.startswith("-"):
                rem.append(line[1:])
            elif line.startswith("+"):
                add.append(line[1:])
        out.append((rem, add))
    return out


def apply_six_hunks(base_text: str, patch_text: str) -> str:
    """Apply the exact 6 hunks of historical patch.diff onto 133 effective lift_savedata.c,
    resolving ONLY the context line component() that gained ||*p=='@' in 133."""
    hunks = re.split(r"(?=^@@ )", patch_text, flags=re.M)[1:]
    assert len(hunks) == 6, f"Expected 6 hunks, got {len(hunks)}"
    text = base_text.replace("\r\n", "\n")
    context_resolutions = 0
    for idx, hk in enumerate(hunks, 1):
        old_lines: list[str] = []
        new_lines: list[str] = []
        for raw in hk.splitlines()[1:]:
            if not raw:
                continue
            tag, body = raw[0], raw[1:]
            if tag == " ":
                if body == OLD_COMPONENT_LINE:
                    body = NEW_COMPONENT_LINE
                    context_resolutions += 1
                old_lines.append(body)
                new_lines.append(body)
            elif tag == "-":
                old_lines.append(body)
            elif tag == "+":
                new_lines.append(body)
            elif raw.startswith("\\ No newline"):
                continue
            else:
                raise AssertionError(f"Unexpected diff line in hunk {idx}: {raw}")
        old_block = "\n".join(old_lines)
        new_block = "\n".join(new_lines)
        count = text.count(old_block)
        assert count == 1, f"Hunk {idx} match count={count}"
        text = text.replace(old_block, new_block, 1)
    assert context_resolutions == 1, f"Expected exactly 1 component() context adjustment, got {context_resolutions}"
    return text


def main() -> None:
    # 0. Record pre-state of 133 candidate and historical 134 files
    manifest_133_before, _ = verify_133_manifest()
    hist_before = {name: sha(TEL_OUT / name) for name in HISTORICAL_FILES}
    assert hist_before["patch.diff"] == EXPECTED_HIST_PATCH_SHA
    assert sha(BASE_133 / "source/lift_savedata.c") == EXPECTED_133_SRC_SHA
    assert sha(BASE_133 / "source/lift_savedata.h") == EXPECTED_133_H_SHA
    assert sha(BASE_133 / "source/lift_savedata_psf.h") == EXPECTED_133_PSF_H_SHA
    assert sha(AUDITOR) == EXPECTED_AUDITOR_SHA

    branch = "e1/t1627-delta134"
    commit = subprocess.check_output(
        ["git", "-C", "/mnt/v/masseffect/me1-sw2", "rev-parse", f"refs/heads/{branch}"],
        text=True,
    ).strip()

    # 1. Prepare /mnt/v/masseffect/build/t134-telemetry/ (never /home or worktrees)
    WORK_SRC.mkdir(parents=True, exist_ok=True)
    WORK_TMP.mkdir(parents=True, exist_ok=True)
    shutil.copy2(BASE_133 / "source/lift_savedata.h", WORK_SRC / "lift_savedata.h")
    shutil.copy2(BASE_133 / "source/lift_savedata_psf.h", WORK_SRC / "lift_savedata_psf.h")

    base_bytes = (BASE_133 / "source/lift_savedata.c").read_bytes()
    assert b"\r\n" not in base_bytes, "Expected LF line endings in 133 effective lift_savedata.c"
    base_text = base_bytes.decode("utf-8")
    hist_patch_text = (TEL_OUT / "patch.diff").read_text(encoding="utf-8").replace("\r\n", "\n")

    # 2. Apply exact 6 hunks onto 133 effective source
    result_text = apply_six_hunks(base_text, hist_patch_text)
    result_src_work = WORK_SRC / "lift_savedata.c"
    result_src_work.write_text(result_text, encoding="utf-8", newline="\n")

    # 3. Generate unified diff via git diff (same indent heuristic as historical patch.diff)
    diff_proc = subprocess.run(
        [
            "git",
            "diff",
            "--no-index",
            "--unified=3",
            str(BASE_133 / "source/lift_savedata.c"),
            str(result_src_work),
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    assert diff_proc.returncode == 1, f"git diff failed rc={diff_proc.returncode}: {diff_proc.stderr}"
    eff_lines = []
    for line in diff_proc.stdout.splitlines(True):
        if line.startswith("diff --git "):
            eff_lines.append("diff --git a/lift_savedata.c b/lift_savedata.c\n")
        elif line.startswith("--- "):
            eff_lines.append("--- a/lift_savedata.c\n")
        elif line.startswith("+++ "):
            eff_lines.append("+++ b/lift_savedata.c\n")
        else:
            eff_lines.append(line)
    eff_diff = "".join(eff_lines)
    eff_patch_work = WORK_SRC / "patch-on-133-effective.diff"
    eff_patch_work.write_text(eff_diff, encoding="utf-8", newline="\n")

    # Verify patch applies cleanly to 133 effective source inside WORK_TMP reproducing exact bytes
    tmp_src = WORK_TMP / "lift_savedata.c"
    shutil.copy2(BASE_133 / "source/lift_savedata.c", tmp_src)
    subprocess.run(
        ["patch", "--batch", "-p1", "-i", str(eff_patch_work)],
        cwd=WORK_TMP,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    assert sha(tmp_src) == sha(result_src_work), "Re-applied effective patch does not reproduce source byte-for-byte"
    tmp_src.unlink()

    # Prove removed/added lines per hunk are 100% identical to historical patch.diff
    hist_changes = parse_hunk_changes(hist_patch_text)
    eff_changes = parse_hunk_changes(eff_diff)
    assert len(hist_changes) == len(eff_changes) == 6
    assert hist_changes == eff_changes, "Effective patch removed/added lines diverge from historical patch.diff"

    # Prove preservation of 129/131 sceKernelStat and 133 '@' contract
    preserved = {
        "component_allows_at_sign": NEW_COMPONENT_LINE in result_text,
        "saved_stat_present": "static int saved_stat(" in result_text,
        "stat_call_present": "static uint64_t stat_call(" in result_text,
        "sceKernelStat_dispatch_present": 'if(EQ("sceKernelStat")){' in result_text,
        "weak_sink_decl_present": "extern void lift_session_log_line(const char*) __attribute__((weak));" in result_text,
    }
    assert all(preserved.values()), f"Preservation check failed: {preserved}"

    # Copy source and effective patch to out/134-savedata-telemetry/ (preserving all historical files)
    result_src_out = TEL_OUT / "lift_savedata.c"
    eff_patch_out = TEL_OUT / "patch-on-133-effective.diff"
    shutil.copy2(result_src_work, result_src_out)
    shutil.copy2(eff_patch_work, eff_patch_out)

    # 4. Compile ONLY lift_savedata.c using exact 133 compile-command.json options
    base_cmd = json.loads((BASE_133 / "compile-command.json").read_text(encoding="utf-8"))
    out_obj = WORK / "lift_savedata.o"
    cmd = []
    for arg in base_cmd:
        if arg == "/mnt/v/masseffect/me1-sw2/out/133-savedata-names-prepared/source/lift_savedata.c":
            cmd.append(str(result_src_work))
        elif arg == "/home/icasula/e2-t1582-compose133/runtime/switch/build-133-savedata-names-ME1/lift_savedata.o":
            cmd.append(str(out_obj))
        else:
            cmd.append(arg)
    assert str(result_src_work) in cmd and str(out_obj) in cmd
    dump(WORK / "compile-command.json", cmd)

    env = os.environ.copy()
    env["TMPDIR"] = str(WORK_TMP)
    compile_log = WORK / "compile.log"
    with compile_log.open("w", encoding="utf-8") as logf:
        subprocess.run(cmd, cwd=WORK, env=env, stdout=logf, stderr=subprocess.STDOUT, check=True)
    assert compile_log.stat().st_size == 0, f"Unexpected compiler output: {compile_log.read_text()}"

    # Ensure lift_savedata.o is the sole .o produced in WORK
    objs_in_work = sorted(p.name for p in WORK.rglob("*.o"))
    assert objs_in_work == ["lift_savedata.o"], f"Unexpected objects in work dir: {objs_in_work}"
    obj_sha = sha(out_obj)
    assert obj_sha != EXPECTED_133_OBJ_SHA

    # 5. Verify symbols, weak sink, relocations, and quick object ISA sanity check
    nm_out = subprocess.check_output(["/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm", str(out_obj)], text=True)
    readelf_s = subprocess.check_output(["/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf", "-Ws", str(out_obj)], text=True)
    readelf_r = subprocess.check_output(["/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf", "-Wr", str(out_obj)], text=True)

    weak_nm_lines = [l.strip() for l in nm_out.splitlines() if "lift_session_log_line" in l]
    assert weak_nm_lines == ["w lift_session_log_line"], f"Unexpected weak symbol nm: {weak_nm_lines}"
    weak_sym_lines = [l.strip() for l in readelf_s.splitlines() if "lift_session_log_line" in l]
    assert any("WEAK" in l and "UND" in l for l in weak_sym_lines), weak_sym_lines
    weak_reloc_lines = [l.strip() for l in readelf_r.splitlines() if "lift_session_log_line" in l]
    assert weak_reloc_lines, "Expected relocations referencing lift_session_log_line"

    for exp_sym in (
        "T lift_savedata_hle",
        "T lift_savedata_set_root",
        "T lift_savedata_set_app_root",
        "T lift_savedata_dialog_respond",
        "t trace_event",
        "t trace_name",
        "t component",
    ):
        assert any(exp_sym in l for l in nm_out.splitlines()), f"Missing expected symbol: {exp_sym}"

    # Verify strong sink provider in unchanged 133 lift_session.o and 133 ELF
    assert BUILD_133_SESS.is_file() and sha(BUILD_133_SESS) == EXPECTED_SESS_OBJ_SHA
    sess_nm = subprocess.check_output(["/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm", str(BUILD_133_SESS)], text=True)
    sess_lines = [l.strip() for l in sess_nm.splitlines() if "lift_session_log_line" in l]
    assert any(" T lift_session_log_line" in l for l in sess_lines), sess_lines

    # Quick object-only ISA check with accredited audit.py (non-authoritative; full ISA runs after E2 link)
    obj_isa_path = WORK / "lift_savedata.o.isa.json"
    subprocess.run(["python3", str(AUDITOR), str(out_obj), str(obj_isa_path)], check=True)
    obj_isa = json.loads(obj_isa_path.read_text(encoding="utf-8"))
    assert not obj_isa["prohibited"] and not obj_isa["observed_sme_sve"]

    symbol_check = {
        "status": "PASS",
        "object": str(out_obj),
        "object_sha256": obj_sha,
        "object_bytes": out_obj.stat().st_size,
        "sole_modified_object": True,
        "weak_sink": {
            "symbol": "lift_session_log_line",
            "nm": weak_nm_lines,
            "readelf_sym": weak_sym_lines,
            "relocations": weak_reloc_lines,
            "strong_provider_object": "lift_session.o",
            "strong_provider_object_sha256": EXPECTED_SESS_OBJ_SHA,
            "strong_provider_nm": sess_lines,
            "base_133_elf_address": "0x000000000a4d1640",
            "expected_resolution": "STRONG_GLOBAL_FUNC_IN_LIFT_SESSION_O",
            "final_link_verification_required": True,
        },
        "object_isa_sanity": {
            "auditor_sha256": EXPECTED_AUDITOR_SHA,
            "decoded_words": obj_isa["decoded_words"],
            "prohibited": len(obj_isa["prohibited"]),
            "observed_sme_sve": len(obj_isa["observed_sme_sve"]),
            "note": "Object-only sanity check; authoritative ISA runs after E2 link and check_nro.",
        },
    }
    dump(WORK / "symbol-check.json", symbol_check)

    delta_proof = {
        "status": "PASS",
        "base_133_effective_source": str(BASE_133 / "source/lift_savedata.c"),
        "base_133_effective_source_sha256": EXPECTED_133_SRC_SHA,
        "historical_patch": str(TEL_OUT / "patch.diff"),
        "historical_patch_sha256": EXPECTED_HIST_PATCH_SHA,
        "effective_patch": str(eff_patch_out),
        "effective_patch_sha256": sha(eff_patch_out),
        "resulting_source": str(result_src_out),
        "resulting_source_sha256": sha(result_src_out),
        "hunk_count": 6,
        "removed_and_added_lines_identical_to_historical_patch": True,
        "only_context_adjustment": "Hunk 2 component() line retains 133 '||*p==\"@\"'",
        "telemetry_only_delta_verified": True,
        "preserved_133_features": preserved,
        "clean_reapply_verified": True,
    }
    dump(WORK / "delta-proof.json", delta_proof)

    # 6. Complete out/134-savedata-telemetry/compose-recipe.json for E2
    recipe = {
        "schema": 1,
        "task": "T1627 (compilacion delta 134)",
        "status": "READY_FOR_COMPOSITION",
        "ready": True,
        "mode": "direct_object_ofiles",
        "branch": branch,
        "commit": commit,
        "base": {
            "nro_id": "133",
            "dir": "/mnt/v/masseffect/me1-sw2/out/133-savedata-names-prepared",
            "composition_commit": "397a90ed6231fc7f7e61787ab247d828ce6d0403",
            "nro_sha256": "bdb64be6207ab7fb2566762072c8681e94cf1369e59353343dfcb673aa6d5bbe",
            "elf_sha256": "3105188b5f63864de1a4ab35ffe84c190edc41bee8173031e21a6492e17404a6",
            "identity_effective_sha256": "1814b745b93607a1fba5491181af12cf8e46402c298e9f288fdf6e69652c3c90",
            "effective_source_path": "/mnt/v/masseffect/me1-sw2/out/133-savedata-names-prepared/source/lift_savedata.c",
            "effective_source_sha256": EXPECTED_133_SRC_SHA,
            "base_object_sha256": EXPECTED_133_OBJ_SHA,
        },
        "origin_telemetry": {
            "commit": "229d9ad3a8142e3357b3b2a63ed67f9a7dffe2cf",
            "historical_patch_path": "/mnt/v/masseffect/me1-sw2/out/134-savedata-telemetry/patch.diff",
            "historical_patch_sha256": EXPECTED_HIST_PATCH_SHA,
            "note": "Historical patch and T1620/T1623/T1624 artifacts preserved unmodified; effective patch applies identical 6 hunks onto 133 effective source retaining sceKernelStat and '@'.",
        },
        "replace_target": "OFILES",
        "library": None,
        "delta_objects": ["lift_savedata.o"],
        "objects_sha256": {"lift_savedata.o": obj_sha},
        "unchanged_runtime_objects_count": 65,
        "corpus": "UNCHANGED",
        "driver": "UNCHANGED",
        "renderer": "UNCHANGED",
        "work_dir": "/mnt/v/masseffect/build/t134-telemetry",
        "outputs": {
            "object_path": str(out_obj),
            "object_sha256": obj_sha,
            "object_bytes": out_obj.stat().st_size,
            "source_path": str(result_src_out),
            "source_sha256": sha(result_src_out),
            "effective_patch_path": str(eff_patch_out),
            "effective_patch_sha256": sha(eff_patch_out),
            "compile_command_path": str(WORK / "compile-command.json"),
            "compile_command_sha256": sha(WORK / "compile-command.json"),
            "compile_log_path": str(compile_log),
            "compile_log_sha256": sha(compile_log),
            "symbol_check_path": str(WORK / "symbol-check.json"),
            "symbol_check_sha256": sha(WORK / "symbol-check.json"),
            "delta_proof_path": str(WORK / "delta-proof.json"),
            "delta_proof_sha256": sha(WORK / "delta-proof.json"),
            "object_isa_sanity_path": str(obj_isa_path),
            "object_isa_sanity_sha256": sha(obj_isa_path),
        },
        "delta_verification": {
            "telemetry_only_delta": True,
            "hunks_matching_historical_patch": 6,
            "preserved_sceKernelStat": True,
            "preserved_at_sign_contract": True,
            "compiler_warnings": 0,
            "object_isa_decoded_words": obj_isa["decoded_words"],
            "object_isa_prohibited": 0,
            "object_isa_observed_sme_sve": 0,
        },
        "weak_sink_resolution": {
            "symbol": "lift_session_log_line",
            "provider_binding": "WEAK_UNDEF",
            "relocations_count": len(weak_reloc_lines),
            "strong_provider_object": "lift_session.o",
            "strong_provider_object_sha256": EXPECTED_SESS_OBJ_SHA,
            "base_133_elf_symbol_address": "0x000000000a4d1640",
            "expected_resolution": "STRONG_GLOBAL_FUNC_IN_LIFT_SESSION_O",
            "resolved_in_final_link": "VERIFY_AT_E2_LINK",
        },
        "review_and_isa": "AFTER_COMPOSITION_AND_CHECK_NRO",
        "ftp": False,
    }
    dump(TEL_OUT / "compose-recipe.json", recipe)

    # 7. Final immutability checks on 133 candidate and historical 134 files
    manifest_133_after, _ = verify_133_manifest()
    assert manifest_133_after == manifest_133_before
    for name, expected in hist_before.items():
        assert sha(TEL_OUT / name) == expected, f"Historical file modified: {name}"

    print("PASS T1627 DELTA 134")
    print("lift_savedata.o SHA256:", obj_sha, "bytes:", out_obj.stat().st_size)
    print("lift_savedata.c SHA256:", sha(result_src_out))
    print("patch-on-133-effective.diff SHA256:", sha(eff_patch_out))
    print("compose-recipe.json SHA256:", sha(TEL_OUT / "compose-recipe.json"))
    print("weak relocs:", weak_reloc_lines)
    print("object ISA sanity words:", obj_isa["decoded_words"], "proh: 0 obs: 0")


if __name__ == "__main__":
    main()
