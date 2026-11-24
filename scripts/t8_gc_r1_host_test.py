"""Build/run real GPU-dirty GC without ASan; test its callback separately with ASan."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import shlex
import re
from concurrent.futures import ThreadPoolExecutor, as_completed

project = Path(__file__).resolve().parents[1]
upstream = Path.home() / "e3-t5-f952-20261123/upstream"
upstream_build = Path.home() / "e3-t5-f952-20261123/build"
native_base = Path.home() / "e3-t8b-nodrain-native-20261123"
root = Path(sys.argv[1]).resolve()
assert not root.exists() and str(root).startswith(str(Path.home()) + "/")
root.mkdir(parents=True)

env = dict(os.environ, T8_OVERLAY_ROOT=str(root), TMPDIR=str(root),
           T8_DRAIN_OVERLAY_INPUT=str(project / "scripts/t8_drain_overlay.py"),
           T8_DRAIN_LIBRARY=str(Path.home() /
                                "e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a"))

def run(command, name, cwd=None, extra_env=None, timeout=300):
    merged = dict(env)
    if extra_env:
        merged.update(extra_env)
    proc = subprocess.run([str(x) for x in command], cwd=cwd, env=merged,
                          text=True, capture_output=True, timeout=timeout)
    (root / f"{name}.log").write_text(proc.stdout + proc.stderr)
    if proc.returncode:
        raise RuntimeError(f"{name} failed rc={proc.returncode}")
    return proc.stdout + proc.stderr

run([sys.executable, project / "scripts/t8_prepare_overlay.py"], "overlay")
# The generated sdl_window.h is a Switch ABI stub, not a dual-platform header.
# A host build must resolve the real upstream PC declaration from the same f952 tree.
(root / "include/sdl_window.h").unlink()
native = root / "native"
shutil.copytree(native_base / "src", native / "src")
shutil.copy2(project / "renderer/switch_videocore/abi/backend.cpp", native / "src/backend.cpp")

commands = json.loads((native_base / "commands.json").read_text())
common = list(commands[0]["command"])
source_index = next(i for i, item in enumerate(common) if item.endswith("/src/backend.cpp"))
flags = common[1:source_index]
flags = [x.replace(str(native_base), str(native)) for x in flags]
flags[:0] = ["-I" + str(root / "include"), "-I" + str(root / "src"),
             "-DT8_BUFFER_GC_HOST_TEST", "-DME1_PC_PIPELINE_CACHE_OVERLAY"]
compiler = commands[0]["command"][0]
objects = {}
sources = {
    "backend": native / "src/backend.cpp",
    "main": native / "src/main.cpp",
    "readback": native / "src/readback.cpp",
}
for name, source in sources.items():
    output = native / f"{name}.o"
    run([compiler, *flags, "-c", source, "-o", output], f"compile-{name}", cwd=upstream_build)
    objects[name] = output

# Determine the conservative TU closure from the headers actually resolved from the
# generated overlay.  This deliberately does not encode a directory list: an inline
# method or embedded class can make a shader-recompiler TU an ABI consumer even when
# the implementation being tested lives in video_core.
compile_db = json.loads((upstream_build / "compile_commands.json").read_text())
raw_link = commands[3]["command"]
linked_outputs = {item for item in raw_link if item.endswith(".o")}
linked_entries = [entry for entry in compile_db if entry.get("output") in linked_outputs]
archive_paths = sorted({item for item in raw_link if item.endswith(".a")})
archive_members = {}
archive_rows = []
archive_unknown = {}
for archive in archive_paths:
    members = run(["ar", "t", upstream_build / archive],
                  "inventory-" + archive.replace("/", "__"), cwd=upstream_build).splitlines()
    archive_members[archive] = members
    target = Path(archive).stem.removeprefix("lib")
    prefix = str(Path(archive).parent / "CMakeFiles" / (target + ".dir")) + "/"
    for entry in compile_db:
        output = entry.get("output", "")
        if output.startswith(prefix) and Path(output).name in members:
            archive_rows.append((archive, Path(output).name, entry))
    known = {member for a, member, _ in archive_rows if a == archive}
    archive_unknown[archive] = sorted(set(members) - known)
archive_entry_ids = {id(entry) for _, _, entry in archive_rows}
all_entries = linked_entries + [entry for _, _, entry in archive_rows]
assert len({entry["output"] for entry in all_entries}) == len(all_entries)
assert len({entry["output"] for entry in linked_entries}) == len(linked_entries)
overlay_headers = sorted((root / "include").rglob("*.h"))
generated_sources = sorted((root / "src").rglob("*.cpp"))
overlay_flags = ["-I" + str(root / "include"), "-I" + str(root / "src"),
                 "-DT8_BUFFER_GC_HOST_TEST", "-DME1_PC_PIPELINE_CACHE_OVERLAY"]

def configure_entry(entry, output=None):
    command = shlex.split(entry["command"])
    original_source = Path(entry["file"])
    if original_source.is_relative_to(upstream / "src"):
        relative = original_source.relative_to(upstream / "src")
        generated = root / "src" / relative
        source = generated if generated.exists() else original_source
    else:
        # CMake also links generated TUs (for example scm_rev.cpp) from the build
        # tree. They still participate in the dependency audit, but cannot have a
        # source replacement under overlay/src.
        relative = Path("@generated") / entry["output"].replace("/", "__")
        source = original_source
    source_pos = command.index(str(original_source))
    command[source_pos] = str(source)
    if output is not None:
        output_pos = command.index("-o") + 1
        command[output_pos] = str(output)
    command[1:1] = overlay_flags
    return relative, source, command

def scan_dependencies(entry):
    relative, source, command = configure_entry(entry)
    dependency_command = []
    skip = False
    for item in command:
        if skip:
            skip = False
            continue
        if item == "-o":
            skip = True
            continue
        if item == "-c":
            continue
        dependency_command.append(item)
    dependency_command += ["-MM", "-MT", entry["output"]]
    proc = subprocess.run(dependency_command, cwd=upstream_build, env=env,
                          text=True, capture_output=True)
    label = str(relative).replace("/", "__")
    (root / f"deps-{label}.log").write_text(proc.stdout + proc.stderr)
    if proc.returncode:
        return {"entry": entry, "relative": str(relative), "source": str(source),
                "returncode": proc.returncode, "overlay_dependencies": []}
    flat = proc.stdout.replace("\\\n", " ")
    dependencies = [str(header) for header in overlay_headers if str(header) in flat]
    return {"entry": entry, "relative": str(relative), "source": str(source),
            "returncode": 0, "overlay_dependencies": dependencies}

with ThreadPoolExecutor(max_workers=int(os.environ.get("T8_BUILD_JOBS", "2"))) as pool:
    scanned = list(pool.map(scan_dependencies, all_entries))
scan_failures = [row for row in scanned if row["returncode"]]
if scan_failures:
    raise RuntimeError("dependency scan failed: " +
                       ", ".join(row["relative"] for row in scan_failures[:5]))

affected_rows = [row for row in scanned
                 if row["overlay_dependencies"] or row["source"].startswith(str(root / "src"))]
affected_outputs = {row["entry"]["output"] for row in affected_rows}
generated_relatives = {str(path.relative_to(root / "src")) for path in generated_sources}
selected_relatives = {row["relative"] for row in affected_rows}
missing_generated = sorted(generated_relatives - selected_relatives)
if missing_generated:
    raise RuntimeError(f"generated overlay sources absent from linked TU closure: {missing_generated}")

# Every linked archive member with a compile database entry is scanned with the
# effective overlay includes. Unknown prebuilt members are recorded; an unknown
# member in the same source tree as an overlaid header cannot be certified.
archive_by_output = {entry["output"]: (archive, member)
                     for archive, member, entry in archive_rows}
third_party_allowlist = set(json.loads((project / "scripts/t8_gc_third_party_archives.json").read_text()))
unselected_layout_consumers = []
for archive, unknown in archive_unknown.items():
    if unknown and archive not in third_party_allowlist:
        unselected_layout_consumers.extend(f"{archive}:{member}" for member in unknown)
if unselected_layout_consumers:
    raise RuntimeError(f"untraceable archive consumers: {unselected_layout_consumers[:10]}")

# Inline/COMDAT providers are especially dangerous: every old provider must be in
# the closure before compilation and link replacement starts.
old_refresh_providers = []
for entry in all_entries:
    old_object = upstream_build / entry["output"]
    if not old_object.exists():
        continue
    symbols = subprocess.run(["nm", "-C", old_object], text=True,
                             capture_output=True, check=True).stdout
    if "Shader::Info::RefreshFlatBuf()" in symbols:
        old_refresh_providers.append(entry["output"])
unselected_refresh_providers = sorted(set(old_refresh_providers) - affected_outputs)
if unselected_refresh_providers:
    raise RuntimeError(f"old RefreshFlatBuf providers outside closure: {unselected_refresh_providers}")

object_dir = native / "objects"
object_dir.mkdir()
jobs = []
link_replacements = {}
for row in affected_rows:
    entry = row["entry"]
    relative = Path(row["relative"])
    output = object_dir / (str(relative).replace("/", "__") + ".o")
    _, _, command = configure_entry(entry, output)
    jobs.append((str(relative), command, output))
    if entry["output"] not in archive_by_output:
        link_replacements[entry["output"]] = output

def compile_affected(job):
    label, command, output = job
    proc = subprocess.run(command, cwd=upstream_build, env=env, text=True,
                          capture_output=True)
    (root / ("compile-" + label.replace("/", "__") + ".log")).write_text(
        proc.stdout + proc.stderr)
    return label, proc.returncode

with ThreadPoolExecutor(max_workers=int(os.environ.get("T8_BUILD_JOBS", "2"))) as pool:
    futures = [pool.submit(compile_affected, job) for job in jobs]
    failures = [result for future in as_completed(futures)
                if (result := future.result())[1] != 0]
if failures:
    raise RuntimeError(f"affected object compilation failed: {failures[:5]}")

hash_file = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
archive_replacements = {}
for archive, member, entry in archive_rows:
    if entry["output"] not in affected_outputs:
        continue
    if len(archive_members[archive]) != len(set(archive_members[archive])):
        raise RuntimeError(f"cannot safely replace duplicate-named member in {archive}")
    patched = archive_replacements.get(archive)
    if patched is None:
        patched = native / "archives" / archive
        patched.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(upstream_build / archive, patched)
        archive_replacements[archive] = patched
    replacement = next(output for label, _, output in jobs
                       if label == next(row["relative"] for row in affected_rows
                                        if row["entry"]["output"] == entry["output"]))
    # ar r uses the input basename as the archive member name.
    member_copy = native / "archive-members" / archive / member
    member_copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(replacement, member_copy)
    run(["ar", "r", patched, member_copy],
        "replace-" + archive.replace("/", "__") + "-" + member, cwd=upstream_build)
for archive, patched in archive_replacements.items():
    run(["ranlib", patched], "ranlib-" + archive.replace("/", "__"), cwd=upstream_build)
    if run(["ar", "t", patched], "audit-" + archive.replace("/", "__"),
           cwd=upstream_build).splitlines() != archive_members[archive]:
        raise RuntimeError(f"archive membership changed: {archive}")

prelink = {
    "linked_compile_db_tus": len(linked_entries),
    "archives": {a: {"members": archive_members[a], "unknown_compile_db": archive_unknown[a],
                     "affected": [m for aa, m, e in archive_rows
                                  if aa == a and e["output"] in affected_outputs],
                     "original_sha256": hash_file(upstream_build / a),
                     "replacement_sha256": hash_file(archive_replacements[a])
                        if a in archive_replacements else None}
                 for a in archive_paths},
    "overlay_headers": [str(path.relative_to(root)) for path in overlay_headers],
    "generated_sources": [str(path.relative_to(root)) for path in generated_sources],
    "closure_tus": [row["relative"] for row in affected_rows],
    "closure": {row["relative"]: [str(Path(dep).relative_to(root))
                                     for dep in row["overlay_dependencies"]]
                for row in affected_rows},
    "old_refresh_flat_buf_providers": old_refresh_providers,
    "unselected_layout_consumers": unselected_layout_consumers,
    "unselected_refresh_flat_buf_providers": unselected_refresh_providers,
    "objects": {label: hash_file(output) for label, _, output in jobs},
}
(root / "prelink-closure.json").write_text(json.dumps(prelink, indent=2) + "\n")

link = [x.replace(str(native_base), str(native)) for x in raw_link]
link = [str(archive_replacements.get(x, link_replacements.get(x, x))) for x in link]
old_affected_arguments = sorted(affected_outputs.intersection(link))
if old_affected_arguments:
    raise RuntimeError(f"pre-link audit found old affected objects: {old_affected_arguments}")
link += ["-Wl,-Map=" + str(root / "native-link.map")]
run(link, "link", cwd=upstream_build)

# Prove that the COMDAT selected in the final ELF uses the overlay layout.  The
# pristine body reads flattened_bufsize_dw at +0xca0; this layout reads it at +0xcb8.
refresh_disassembly = run(
    ["llvm-objdump-19", "-d", "--disassemble-symbols=_ZN6Shader4Info14RefreshFlatBufEv",
     native / "native-replay"], "elf-refresh-flat-buf", cwd=upstream_build)
new_layout = re.search(r"movl\s+0xcb8\(%rdi\),\s*%eax", refresh_disassembly) is not None
old_layout = re.search(r"movl\s+0xca0\(%rdi\),\s*%eax", refresh_disassembly) is not None
if not new_layout or old_layout:
    raise RuntimeError(f"final ELF RefreshFlatBuf layout mismatch: new={new_layout} old={old_layout}")

# Check the other ABI boundary and the linked inline/COMDAT serialization
# providers. The old unordered_set Module destructor begins at +0xd0; the
# overlaid std::set layout begins at +0xb0.
module_disassembly = run(
    ["llvm-objdump-19", "-d", "--disassemble-symbols=_ZN5Sirit6ModuleD2Ev",
     native / "native-replay"], "elf-sirit-module", cwd=upstream_build)
if not re.search(r"movq\s+0xb0\(%rdi\),\s*%rdi", module_disassembly) or \
        re.search(r"movq\s+0xd0\(%rdi\),\s*%rdi", module_disassembly):
    raise RuntimeError("final ELF retained the old Sirit::Module destructor layout")
elf_symbols = run(["nm", "-C", native / "native-replay"],
                  "elf-abi-symbols", cwd=upstream_build)
for symbol in ("Sirit::Module::~Module()", "Shader::Info::RefreshFlatBuf()",
               "Shader::RefreshSrt(", "Shader::PersistentSrtInfo::Serialize(",
               "Shader::PersistentSrtInfo::Deserialize("):
    if symbol not in elf_symbols:
        raise RuntimeError(f"missing final ABI/COMDAT provider: {symbol}")

# Exercise the exact callback factory after its creator frame has returned. This
# ASan test deliberately has no Core::Memory/MemoryManager or Vulkan instance.
callback_test = root / "callback-asan"
run([compiler, "-std=gnu++23", "-O1", "-g", "-fno-omit-frame-pointer",
     "-fsanitize=address", "-I" + str(root / "include"), "-I" + str(upstream / "src"),
     project / "tests/t8_gc_callback_asan.cpp", "-o", callback_test],
    "compile-callback-asan", cwd=upstream_build)
run([callback_test], "callback-asan", cwd=root,
    extra_env={"ASAN_OPTIONS": "detect_stack_use_after_return=1:halt_on_error=1"})

run_dir = root / "run"
run_dir.mkdir()
(run_dir / "user-data").mkdir()
manifest = Path.home() / "e3-t5-f952-20261123/capture/manifest-ext4.json"
log = run(["xvfb-run", "-a", "-e", run_dir / "xvfb.log", "-s",
           "-screen 0 1280x720x24 -extension GLX", native / "native-replay",
           manifest, "0x56420000"], "run", cwd=run_dir, timeout=180,
          extra_env={"T8_FORCE_BUFFER_GC": "1", "T8B_SUBMIT_PROBE": "0",
                     "XDG_DATA_HOME": str(run_dir / "user-data"),
                     "SDL_AUDIO_DRIVER": "dummy", "SDL_VIDEODRIVER": "x11",
                     "LP_NUM_THREADS": "1"})
callback_rows = [(int(a), int(b), int(c)) for a, b, c in
                 re.findall(r"T8_GC_R1_CALLBACK bytes=(\d+) ranges=(\d+) offset=(\d+)", log)]
byte_match_rows = [(int(a), b == "true") for a, b in
                   re.findall(r"T8_GC_R1_BYTES_MATCH bytes=(\d+) equal=(true|false)", log)]
callbacks = len(callback_rows)
assert callbacks > 0 and all(a > 0 and b > 0 for a, b, _ in callback_rows), \
    "forced GC produced no non-empty deferred GPU readback"
assert byte_match_rows and all(equal for _, equal in byte_match_rows), \
    "real GPU-dirty victim bytes did not survive deferred readback"
# The global dup_filter_sink suppresses repeated BYTES_MATCH messages.
# The callback's range counter, not INFO line count, is authoritative.
logged_range_bytes = sum(size for size, _ in byte_match_rows)
callback_bytes = sum(row[0] for row in callback_rows)
offsets = [row[2] for row in callback_rows]
wraps = sum(current < previous for previous, current in zip(offsets, offsets[1:]))
assert wraps > 0, "forced GC did not exercise download staging wrap"
assert "T8B_ERROR" not in log
present = run_dir / "present-3.rgba"
reference = native_base / "color-2268/present-3.rgba"
assert present.read_bytes() == reference.read_bytes()

result = {
    "pass": True,
    "callbacks": callbacks,
    "callback_bytes": sum(row[0] for row in callback_rows),
    "gpu_dirty_byte_comparisons": len(byte_match_rows),
    "logged_gpu_dirty_bytes_compared": logged_range_bytes,
    "callback_bytes_reported": callback_bytes,
    "duplicate_filtered_log_gap": callback_bytes - logged_range_bytes,
    "staging_wraps": wraps,
    "callback_asan_without_memory_manager": True,
    "present_bytes": present.stat().st_size,
    "present_sha256": hash_file(present),
    "reference_sha256": hash_file(reference),
    "objects": {name: {"source": str(sources[name]), "sha256": hash_file(path)}
                for name, path in objects.items()},
    "include_closure_objects_rebuilt": len(jobs),
    "archive_members_rebuilt": sum(len(v["affected"]) for v in prelink["archives"].values()),
    "sirit_module_new_layout": True,
    "linked_compile_db_tus": len(linked_entries),
    "generated_overlay_sources_compiled": len(generated_sources),
    "unselected_layout_consumers": unselected_layout_consumers,
    "refresh_flat_buf_new_layout": new_layout,
    "refresh_flat_buf_old_layout": old_layout,
    "refresh_flat_buf_disassembly_sha256": hash_file(root / "elf-refresh-flat-buf.log"),
    "prelink_closure_sha256": hash_file(root / "prelink-closure.json"),
    "buffer_object_sha256": hash_file(next(output for label, _, output in jobs
                                               if label == "video_core/buffer_cache/buffer.cpp")),
    "generated_buffer_cache_sha256": hash_file(root / "src/video_core/buffer_cache/buffer_cache.cpp"),
    "overlay_commit": subprocess.check_output(
        ["git", "-C", project, "rev-parse", "HEAD"], text=True).strip(),
    "oom_recovery_enabled": False,
}
(root / "results.json").write_text(json.dumps(result, indent=2) + "\n")
(root / "RECIPE.txt").write_text(
    f"python3 {project / 'scripts/t8_gc_r1_host_test.py'} <new-ext4-output-dir>\n"
    "Builds backend/main/readback plus the conservative include closure of every generated "
    "overlay header/source and linked static-archive members from one generated set, audits all linked layout consumers before "
    "link, verifies the final RefreshFlatBuf layout, "
    "links the GPU harness without ASan, forces the restored GC only in the host-test build, "
    "checks a real staging wrap and full RGBA, then tests the callback factory separately under "
    "ASan without Core::Memory/MemoryManager.\n")
print(json.dumps(result, indent=2))
