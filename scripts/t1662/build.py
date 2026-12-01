#!/usr/bin/env python3
import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

REPO_GIT = "/mnt/v/masseffect/me1-sw2/.git"
OUT_DIR = Path("/mnt/v/masseffect/me1-sw2/out/profile-lifecycle-fix")
BUILD_DIR = Path("/tmp/me1-build/t1656-t351")
BASE_GPU_ARCHIVE = Path("/mnt/v/masseffect/me1-sw2/out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a")
BASE_GPU_ARCHIVE_SHA256 = "1bd38d9098b9bd60d4c29809362b3e9509833eef2ef61ae57510741241a5f671"
PRODUCER_RECEIPT = Path("/home/icasula/e2-t1404-merged/merged-receipt.json")
PRODUCER_BUFFER_CACHE = Path("/home/icasula/e2-t1404-merged/source/buffer_cache.cpp")
MEMBER_NAME = "src__video_core__buffer_cache__buffer_cache.cpp.o"
AR = "/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git_show(commit: str, rel_path: str) -> bytes:
    return subprocess.check_output(["git", f"--git-dir={REPO_GIT}", "show", f"{commit}:{rel_path}"])


def export_verified(commit: str, rel_path: str, dst: Path) -> dict:
    blob = git_show(commit, rel_path)
    blob_sha = sha256_bytes(blob)
    dst.parent.mkdir(parents=True, exist_ok=True)
    dst.write_bytes(blob)
    file_sha = sha256_file(dst)
    if file_sha != blob_sha:
        raise RuntimeError(f"Identity mismatch for {rel_path}: {file_sha} != {blob_sha}")
    return {
        "repo_path": rel_path,
        "commit": commit,
        "blob_sha256": blob_sha,
        "compiled_path": str(dst),
        "compiled_sha256": file_sha,
        "match": True,
    }


def extract_archive_member_hashes(archive: Path) -> dict[str, str]:
    members = subprocess.check_output([AR, "t", str(archive)], text=True).splitlines()
    hashes = {}
    with tempfile.TemporaryDirectory(dir=str(BUILD_DIR)) as td:
        subprocess.check_call([AR, "x", str(archive)], cwd=td)
        for m in members:
            p = Path(td) / m
            hashes[m] = sha256_file(p)
    return hashes


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--commit", required=True)
    args = ap.parse_args()
    commit = subprocess.check_output(["git", f"--git-dir={REPO_GIT}", "rev-parse", args.commit], text=True).strip()

    if BUILD_DIR.exists():
        shutil.rmtree(BUILD_DIR)
    src_dir = BUILD_DIR / "src"
    c_dir = BUILD_DIR / "c"
    src_dir.mkdir(parents=True, exist_ok=True)
    c_dir.mkdir(parents=True, exist_ok=True)

    # 1. Export and verify C++ consumer sources from exact commit
    identity_records = []
    bc_rec = export_verified(commit, "renderer/switch_videocore/effective/buffer_cache.cpp", src_dir / "buffer_cache.cpp")
    t351_rec = export_verified(commit, "renderer/switch_videocore/diagnostics/t351_host_import.h", src_dir / "t351_host_import.h")
    ls_h_rec = export_verified(commit, "runtime/switch/source/lift_session.h", src_dir / "lift_session.h")
    identity_records.extend([bc_rec, t351_rec, ls_h_rec])

    prod_bc_sha = sha256_file(PRODUCER_BUFFER_CACHE)
    if bc_rec["compiled_sha256"] != prod_bc_sha:
        raise RuntimeError(f"buffer_cache.cpp mismatch vs producer: {bc_rec['compiled_sha256']} != {prod_bc_sha}")

    # 2. Build ONLY buffer_cache.cpp with exact producer command + patched headers first
    prod_meta = json.loads(PRODUCER_RECEIPT.read_text())
    prod_item = next(x for x in prod_meta["objects"] if x["member"] == MEMBER_NAME)
    cpp_cmd = list(prod_item["command"])
    # Insert -I<src_dir> and -include <src_dir>/lift_session.h right after compiler binary
    # so committed t351_host_import.h and lift_session.h win over sibling includes in producer source dirs
    cpp_cmd.insert(1, f"-I{src_dir}")
    cpp_cmd.insert(2, "-include")
    cpp_cmd.insert(3, str(src_dir / "lift_session.h"))
    dep_file = BUILD_DIR / f"{MEMBER_NAME}.d"
    obj_file = BUILD_DIR / MEMBER_NAME
    for i, tok in enumerate(cpp_cmd):
        if tok == "-MF":
            cpp_cmd[i + 1] = str(dep_file)
        elif tok == "-o":
            cpp_cmd[i + 1] = str(obj_file)
        elif tok == "/home/icasula/e2-t1404-merged/source/buffer_cache.cpp":
            cpp_cmd[i] = str(src_dir / "buffer_cache.cpp")

    res = subprocess.run(cpp_cmd, capture_output=True, text=True)
    (OUT_DIR / "buffer_cache-t1662-build.log").write_text(res.stdout + res.stderr)
    if res.returncode != 0:
        raise RuntimeError(f"buffer_cache.cpp compile failed (rc={res.returncode}):\n{res.stderr}")

    # Verify dependency file actually used committed headers, not producer original t351_host_import.h
    dep_text = dep_file.read_text()
    assert str(src_dir / "t351_host_import.h") in dep_text, "Committed t351_host_import.h not included!"
    assert str(src_dir / "lift_session.h") in dep_text, "Committed lift_session.h not included!"
    assert "/home/icasula/e2-t1404-merged/source/t351_host_import.h" not in dep_text, "Old t351_host_import.h leaked!"

    new_obj_sha = sha256_file(obj_file)
    promoted_obj = OUT_DIR / "src__video_core__buffer_cache__buffer_cache-t1662.cpp.o"
    shutil.copy2(obj_file, promoted_obj)
    assert sha256_file(promoted_obj) == new_obj_sha

    # 3. Replace ONLY MEMBER_NAME in a copy of BASE_GPU_ARCHIVE
    base_archive_sha = sha256_file(BASE_GPU_ARCHIVE)
    if base_archive_sha != BASE_GPU_ARCHIVE_SHA256:
        raise RuntimeError(f"Base GPU archive hash mismatch: {base_archive_sha}")

    base_member_hashes = extract_archive_member_hashes(BASE_GPU_ARCHIVE)
    new_archive = BUILD_DIR / "libshadps4_videocore_sw2-t1662.a"
    shutil.copy2(BASE_GPU_ARCHIVE, new_archive)
    ar_cmd = [AR, "rD", str(new_archive), str(obj_file)]
    subprocess.check_call(ar_cmd)
    new_member_hashes = extract_archive_member_hashes(new_archive)

    if set(base_member_hashes.keys()) != set(new_member_hashes.keys()):
        raise RuntimeError("Archive member set changed!")
    changed_members = [m for m in base_member_hashes if base_member_hashes[m] != new_member_hashes[m]]
    if changed_members != [MEMBER_NAME]:
        raise RuntimeError(f"Expected only {MEMBER_NAME} to change, got: {changed_members}")
    if new_member_hashes[MEMBER_NAME] != new_obj_sha:
        raise RuntimeError("Archive member hash != compiled object hash!")

    promoted_archive = OUT_DIR / "libshadps4_videocore_sw2-t1662.a"
    shutil.copy2(new_archive, promoted_archive)
    new_archive_sha = sha256_file(promoted_archive)

    # 4. Rebuild the 4 C objects from the SAME commit (with fixed lift_session.h)
    eff_meta = json.loads((OUT_DIR / "effective-sources.json").read_text())
    base_c_cmd = eff_meta["objects"]["lift_session.o"]["compile_command"]
    c_flags = [f for f in base_c_cmd[1:base_c_cmd.index("-MF")] if f != "-MD"]
    c_flags = ["-I/opt/devkitpro/portlibs/switch2/include"] + c_flags

    c_sources = [
        "runtime/switch/source/lift_session.c",
        "runtime/switch/source/lift_session.h",
        "runtime/switch/source/lift_overlay.c",
        "runtime/switch/profiler/switch_capture.c",
        "runtime/switch/profiler/capture.h",
        "runtime/switch/profiler/driver_profile.h",
        "runtime/switch/profiler/profiler.c",
        "runtime/switch/profiler/profiler.h",
    ]
    c_identity = []
    for p in c_sources:
        c_identity.append(export_verified(commit, p, c_dir / Path(p).name))

    extra_headers = subprocess.check_output(
        ["git", f"--git-dir={REPO_GIT}", "ls-tree", "-r", "--name-only", commit, "runtime/switch/source"],
        text=True,
    ).splitlines()
    for p in extra_headers:
        if p.endswith(".h") and p != "runtime/switch/source/lift_session.h":
            (c_dir / Path(p).name).write_bytes(git_show(commit, p))

    c_objects = []
    for name, rel in [
        ("lift_session", "runtime/switch/source/lift_session.c"),
        ("profiler", "runtime/switch/profiler/profiler.c"),
        ("switch_capture", "runtime/switch/profiler/switch_capture.c"),
        ("lift_overlay", "runtime/switch/source/lift_overlay.c"),
    ]:
        src = c_dir / f"{name}.c"
        obj = c_dir / f"{name}.o"
        cmd = [base_c_cmd[0], f"-I{c_dir}"] + c_flags + ["-DPF_BUILD_ENABLE=1", "-c", str(src), "-o", str(obj)]
        r = subprocess.run(cmd, capture_output=True, text=True)
        (OUT_DIR / f"{name}-t1656-build.log").write_text(r.stdout + r.stderr)
        if r.returncode != 0:
            raise RuntimeError(f"{name}.c compile failed (rc={r.returncode}):\n{r.stderr}")
        osha = sha256_file(obj)
        dst_obj = OUT_DIR / f"{name}-t1656.o"
        shutil.copy2(obj, dst_obj)
        c_objects.append({
            "name": f"{name}.o",
            "repo_path": rel,
            "source_sha256": sha256_file(src),
            "commit": commit,
            "command": cmd,
            "exit": r.returncode,
            "object_path": f"out/profile-lifecycle-fix/{name}-t1656.o",
            "object_sha256": osha,
        })

    (OUT_DIR / "t1656-objects.json").write_text(json.dumps(c_objects, indent=2) + "\n")

    receipt = {
        "task": "T1662",
        "commit": commit,
        "temp_build_dir": str(BUILD_DIR),
        "identity_gate": {
            "status": "PASS",
            "cpp_sources": identity_records,
            "c_sources": c_identity,
            "producer_buffer_cache_sha256": prod_bc_sha,
            "producer_buffer_cache_match": True,
        },
        "cpp_consumer": {
            "member": MEMBER_NAME,
            "repo_path": "renderer/switch_videocore/effective/buffer_cache.cpp",
            "source_sha256": bc_rec["compiled_sha256"],
            "headers_overridden": {
                "t351_host_import.h": t351_rec["compiled_sha256"],
                "lift_session.h": ls_h_rec["compiled_sha256"],
            },
            "command": cpp_cmd,
            "exit": res.returncode,
            "object_path": "out/profile-lifecycle-fix/src__video_core__buffer_cache__buffer_cache-t1662.cpp.o",
            "object_sha256": new_obj_sha,
            "base_object_sha256": base_member_hashes[MEMBER_NAME],
        },
        "renderer_archive": {
            "base_path": "out/124-terminal-fixed/candidate-inputs/gpu/libshadps4_videocore_sw2.a",
            "base_sha256": base_archive_sha,
            "new_path": "out/profile-lifecycle-fix/libshadps4_videocore_sw2-t1662.a",
            "new_sha256": new_archive_sha,
            "ar_command": ar_cmd,
            "total_members": len(new_member_hashes),
            "changed_members": changed_members,
            "unchanged_members_count": len(new_member_hashes) - len(changed_members),
            "unchanged_members_preserved_by_hash": True,
        },
        "c_objects": c_objects,
    }
    (OUT_DIR / "t1662-build-receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({
        "status": "BUILD_OK",
        "commit": commit,
        "buffer_cache_o_sha256": new_obj_sha,
        "archive_sha256": new_archive_sha,
        "unchanged_members": len(new_member_hashes) - 1,
        "c_objects": {o["name"]: o["object_sha256"] for o in c_objects},
    }, indent=2))


if __name__ == "__main__":
    main()
