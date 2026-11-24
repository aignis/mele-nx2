"""Build and run the preventive GC host test (clean-only victim filter, NRO 10).

Reuses the same overlay + include-closure + archive-replacement pipeline as
t8_gc_g3_test.py, but compiles with -DT8_GC_PREVENTIVE, links
tests/t8_gc_preventive_test.cpp and runs it under xvfb with the Vulkan
validation layer and T8_FORCE_BUFFER_GC=1.

Verifies the three decisive cases on a real Vulkan device (lavapipe):
  A. a GPU-modified buffer (pending GPU write) is omitted and preserved;
  B. a clean buffer is evicted and reconstructed byte-identically on reuse;
  C. a DMA/BDA-exposed buffer is omitted and preserved.
"""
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
             "-DT8_BUFFER_GC_HOST_TEST", "-DME1_PC_PIPELINE_CACHE_OVERLAY",
             "-DT8_GC_PREVENTIVE"]
compiler = commands[0]["command"][0]
objects = {}
sources = {
    "backend": native / "src/backend.cpp",
    "readback": native / "src/readback.cpp",
}
for name, source in sources.items():
    output = native / f"{name}.o"
    run([compiler, *flags, "-c", source, "-o", output], f"compile-{name}", cwd=upstream_build)
    objects[name] = output
prev_object = native / "prevtest.o"
run([compiler, *flags, "-c", str(project / "tests/t8_gc_preventive_test.cpp"),
     "-o", prev_object], "compile-prevtest", cwd=upstream_build)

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
all_entries = linked_entries + [entry for _, _, entry in archive_rows]
assert len({entry["output"] for entry in all_entries}) == len(all_entries)
overlay_headers = sorted((root / "include").rglob("*.h"))
generated_sources = sorted((root / "src").rglob("*.cpp"))
overlay_flags = ["-I" + str(root / "include"), "-I" + str(root / "src"),
                 "-DT8_BUFFER_GC_HOST_TEST", "-DME1_PC_PIPELINE_CACHE_OVERLAY",
                 "-DT8_GC_PREVENTIVE"]


def configure_entry(entry, output=None):
    command = shlex.split(entry["command"])
    original_source = Path(entry["file"])
    if original_source.is_relative_to(upstream / "src"):
        relative = original_source.relative_to(upstream / "src")
        generated = root / "src" / relative
        source = generated if generated.exists() else original_source
    else:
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


jobs_n = int(os.environ.get("T8_BUILD_JOBS", "2"))
with ThreadPoolExecutor(max_workers=jobs_n) as pool:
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

archive_by_output = {entry["output"]: (archive, member)
                     for archive, member, entry in archive_rows}
third_party_allowlist = set(json.loads((project / "scripts/t8_gc_third_party_archives.json").read_text()))
unselected_layout_consumers = []
for archive, unknown in archive_unknown.items():
    if unknown and archive not in third_party_allowlist:
        unselected_layout_consumers.extend(f"{archive}:{member}" for member in unknown)
if unselected_layout_consumers:
    raise RuntimeError(f"untraceable archive consumers: {unselected_layout_consumers[:10]}")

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


with ThreadPoolExecutor(max_workers=jobs_n) as pool:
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
    member_copy = native / "archive-members" / archive / member
    member_copy.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(replacement, member_copy)
    run(["ar", "r", patched, member_copy],
        "replace-" + archive.replace("/", "__") + "-" + member, cwd=upstream_build)
for archive, patched in archive_replacements.items():
    run(["ranlib", patched], "ranlib-" + archive.replace("/", "__"), cwd=upstream_build)

link = [x.replace(str(native_base), str(native)) for x in raw_link]
link = [str(archive_replacements.get(x, link_replacements.get(x, x))) for x in link]
link[link.index(str(native / "main.o"))] = str(prev_object)
oi = link.index("-o")
link[oi + 1] = str(native / "t8-gc-preventive")
link += ["-Wl,-Map=" + str(root / "g3-link.map")]
run(link, "link", cwd=upstream_build)

run_dir = root / "run"
run_dir.mkdir()
(run_dir / "user-data").mkdir()
layer = Path.home() / "e3-bink-diag-20261124/bankfix-20261124-0556/validation-layer/usr"
prev_env = {
    "VK_INSTANCE_LAYERS": "VK_LAYER_KHRONOS_validation",
    "VK_LAYER_PATH": str(layer / "share/vulkan/explicit_layer.d"),
    "LD_LIBRARY_PATH": str(layer / "lib/x86_64-linux-gnu") + ":" +
                       os.environ.get("LD_LIBRARY_PATH", ""),
    "XDG_DATA_HOME": str(run_dir / "user-data"),
    "SDL_AUDIO_DRIVER": "dummy",
    "SDL_VIDEODRIVER": "x11",
    "LP_NUM_THREADS": "1",
    "T8_FORCE_BUFFER_GC": "1",
}
log = run(["xvfb-run", "-a", "-e", str(run_dir / "xvfb.log"), "-s",
           "-screen 0 1280x720x24 -extension GLX", str(native / "t8-gc-preventive")],
          "run", cwd=run_dir, timeout=300, extra_env=prev_env)
if "T8_GC_PREVENTIVE_PASS" not in log:
    raise RuntimeError("preventive GC test did not pass")
vuids = sorted(set(re.findall(r"VUID-[A-Za-z0-9-]+", log)))
pre_existing_vuids = {"VUID-VkDeviceCreateInfo-pNext-pNext"}
new_vuids = [v for v in vuids if v not in pre_existing_vuids]
if new_vuids:
    raise RuntimeError(f"new validation errors: {new_vuids}")

evicted_rows = [int(x) for x in re.findall(r"T8_GC_PREVENTIVE_EVICTED bytes=(\d+)", log)]
omitted_rows = [int(x) for x in re.findall(r"T8_GC_PREVENTIVE_OMITTED bytes=(\d+)", log)]
compared_rows = [int(x) for x in re.findall(r"T8_GC_PREVENTIVE_COMPARED bytes=(\d+)", log)]
evicted_bytes = sum(evicted_rows)
omitted_bytes = sum(omitted_rows)
compared_bytes = sum(compared_rows)
# One forced GC over the whole case set: the clean 64 KiB buffer and the quota
# clean 32 KiB buffer are evicted; the GPU-modified (64 KiB + 64x32 KiB quota),
# DMA-exposed (64 KiB), joined DMA-exposed (128 KiB), is_picked (64 KiB) and
# CPU-dirty (64 KiB) victims are omitted; the reconstructed 64 KiB buffer is
# byte-compared. These are lower bounds so the recipe stays robust to case layout.
assert evicted_bytes >= 0x18000, f"evicted bytes {evicted_bytes}"
assert omitted_bytes >= 0x260000, f"omitted bytes {omitted_bytes}"
assert compared_bytes == 0x10000, f"compared bytes {compared_bytes}"
run([sys.executable, project / "scripts/t8_gc_trace_verify.py", str(run_dir)], "trace-verify")
trace_result = json.loads((run_dir / "trace-verify.json").read_text())

result = {
    "pass": True,
    "trace": trace_result,
    "evicted_bytes": evicted_bytes,
    "omitted_bytes": omitted_bytes,
    "compared_bytes": compared_bytes,
    "validation_vuids": vuids,
    "new_validation_vuids": new_vuids,
    "closure_objects_rebuilt": len(jobs),
    "archive_members_rebuilt": sum(1 for a, m, e in archive_rows
                                   if e["output"] in affected_outputs),
    "unselected_layout_consumers": unselected_layout_consumers,
    "binary_sha256": hash_file(native / "t8-gc-preventive"),
    "overlay_commit": subprocess.check_output(
        ["git", "-C", project, "rev-parse", "HEAD"], text=True).strip(),
}
(root / "results.json").write_text(json.dumps(result, indent=2) + "\n")
(root / "RECIPE.txt").write_text(
    f"T8_BUILD_JOBS=2 python3 {project / 'scripts/t8_gc_preventive_test.py'} <new-ext4-output-dir>\n"
    "Generates the overlay with the preventive GC cut, rebuilds the include closure with "
    "-DT8_GC_PREVENTIVE, links the preventive host test against real VMA and runs it under "
    "xvfb with VK_LAYER_KHRONOS_validation and T8_FORCE_BUFFER_GC=1.\n")
print(json.dumps(result, indent=2))
