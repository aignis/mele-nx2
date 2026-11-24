"""Closed-provenance G3 GPU bank; derived from t8_gc_g3_test at a51363f2.

Reuses the same overlay + include-closure + archive-replacement pipeline as
t8_gc_r1_host_test.py, but links tests/t8_gc_g3_unique_buffer.cpp instead of the
replay main, and runs it under xvfb with the Vulkan validation layer.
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
from t8_link_inventory import Inventory, direct_entry, compare_map_elf, digest, ProvenanceError, normalized_dependencies
from concurrent.futures import ThreadPoolExecutor, as_completed

project = Path(__file__).resolve().parents[1]
upstream = Path.home() / "e3-t5-f952-20261123/upstream"
upstream_build = Path.home() / "e3-t5-f952-20261123/build"
native_base = Path.home() / "e3-t8b-nodrain-native-20261123"
root = Path(sys.argv[1]).resolve()
assert not root.exists() and str(root).startswith(str(Path.home()) + "/")
root.mkdir(parents=True)
recipe_root=root/'recipe-sources';recipe_root.mkdir()
recipe_hashes={}
for source in sorted((project/'scripts').glob('t8*.py')):
    target=recipe_root/source.name;target.write_bytes(source.read_bytes());recipe_hashes[str(source)]=hashlib.sha256(source.read_bytes()).hexdigest()
(root/'recipe-hashes.json').write_text(json.dumps(recipe_hashes,indent=2))
(root/'worktree.patch').write_bytes(subprocess.check_output(['git','-C',project,'diff','--binary','HEAD']))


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
             "-DT8_BUFFER_GC_HOST_TEST", "-DME1_PC_PIPELINE_CACHE_OVERLAY"]
compiler = commands[0]["command"][0]
objects = {}
custom_records = []
sources = {
    "backend": native / "src/backend.cpp",
    "readback": native / "src/readback.cpp",
}
for name, source in sources.items():
    output = native / f"{name}.o"
    run([compiler, *flags, "-c", source, "-o", output], f"compile-{name}", cwd=upstream_build)
    objects[name] = output
    custom_records.append(dict(output=str(output),source=str(source),command=[compiler,*flags,"-c",str(source),"-o",str(output)],source_sha256=digest(source),sha256=digest(output),kind="custom-rebuilt"))
g3_object = native / "g3test.o"
run([compiler, *flags, "-c", str(project / "tests/t8_gc_g3_unique_buffer.cpp"),
     "-o", g3_object], "compile-g3test", cwd=upstream_build)

# Session identities are a test-bank bridge only; Switch must use real lift_session.
session = root / 'bank_session.cpp'
build_id = subprocess.check_output(['git','-C',project,'rev-parse','HEAD'],text=True).strip()[:32]
run_id = hashlib.sha256(str(root).encode()).hexdigest()[:32]
session.write_text('extern "C" const char* lift_session_build(){return "'+build_id+'";}\nextern "C" const char* lift_session_run(){return "'+run_id+'";}\n')
session_obj = native / 'bank_session.o'
run([compiler,*flags,'-c',session,'-o',session_obj],'compile-session',cwd=upstream_build)
custom_records.append(dict(output=str(session_obj),source=str(session),command=[compiler,*flags,'-c',str(session),'-o',str(session_obj)],source_sha256=digest(session),sha256=digest(session_obj),kind='bank-only-session'))
custom_records.append(dict(output=str(g3_object),source=str(project/'tests/t8_gc_g3_unique_buffer.cpp'),command=[compiler,*flags,'-c',str(project/'tests/t8_gc_g3_unique_buffer.cpp'),'-o',str(g3_object)],source_sha256=digest(project/'tests/t8_gc_g3_unique_buffer.cpp'),sha256=digest(g3_object),kind='bank-main'))
compile_db = json.loads((upstream_build / "compile_commands.json").read_text())
raw_link = commands[3]["command"]
# Resolve every direct object before link; no filtering unknowns out of the DB.
raw_link = [str(g3_object) if x==str(native_base/'main.o') else
            str(objects['backend']) if x==str(native_base/'backend.o') else
            str(objects['readback']) if x==str(native_base/'readback.o') else x for x in raw_link]
raw_link.append(str(session_obj))
inventory = Inventory(upstream_build,root,compile_db,upstream)
custom_by_output={str(Path(x['output']).resolve()):x for x in custom_records}
linked_entries=[]
for item in raw_link:
    if not item.endswith('.o'):continue
    if str((upstream_build/item).resolve()) in custom_by_output:continue
    linked_entries.append(direct_entry(item,upstream_build,inventory.by_output))
archive_paths=sorted({item for item in raw_link if item.endswith('.a')})
archive_rows=[];archive_by_output={};opaque_rows=[]
for archive in archive_paths:
    for member in inventory.archive(archive):
        if member['entry'] is None:opaque_rows.append(member);continue
        entry=member['entry'];archive_rows.append((archive,member['unique_member'],entry))
        if entry['output'] in archive_by_output:raise ProvenanceError('one object occurs in multiple archives')
        archive_by_output[entry['output']]=(archive,member['unique_member'])
all_entries=linked_entries+[entry for _,_,entry in archive_rows]
if len({e['absolute_output'] for e in all_entries})!=len(all_entries):raise ProvenanceError('duplicate compile output provenance')
inventory.write(root/'archive-provenance-before.json')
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
    resolved=normalized_dependencies(proc.stdout,upstream_build)
    dependencies = [str(header) for header in overlay_headers if str(header.resolve()) in resolved]
    return {"entry": entry, "relative": str(relative), "source": str(source),
            "returncode": 0, "overlay_dependencies": dependencies}


jobs_n = int(os.environ.get("T8_BUILD_JOBS", "2"))
with ThreadPoolExecutor(max_workers=jobs_n) as pool:
    scanned = list(pool.map(scan_dependencies, all_entries))
scan_failures = [row for row in scanned if row["returncode"]]
if scan_failures:
    raise RuntimeError("dependency scan failed: " +
                       ", ".join(row["relative"] for row in scan_failures[:5]))

forced_outputs={entry['output'] for archive,member,entry in archive_rows
                if next(r for r in inventory.archives[archive]['rows'] if r['unique_member']==member)['force_rebuild']}
affected_rows = [row for row in scanned
                 if row["overlay_dependencies"] or row["source"].startswith(str(root / "src")) or row["entry"]["output"] in forced_outputs]
affected_outputs = {row["entry"]["output"] for row in affected_rows}
generated_relatives = {str(path.relative_to(root / "src")) for path in generated_sources}
selected_relatives = {row["relative"] for row in affected_rows}
missing_generated = sorted(generated_relatives - selected_relatives)
if missing_generated:
    raise RuntimeError(f"generated overlay sources absent from linked TU closure: {missing_generated}")

unselected_layout_consumers=[]
# Opaque FFmpeg is pinned binary package only; forbid any project-layout provider.
opaque_symbols=run(['nm','-C','--defined-only',*[inventory.archives[a]['packed'] for a in archive_paths if any(r['entry'] is None for r in inventory.archives[a]['rows'])]],'opaque-symbols',cwd=upstream_build)
for signature in ['Shader::Info::','Sirit::Module::','VideoCore::UniqueBuffer::','VideoCore::Buffer::','Vulkan::Scheduler::']:
    if signature in opaque_symbols:raise ProvenanceError('project-layout provider inside opaque vendor package: '+signature)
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

# Freeze all effective source files before compiling the selected closure.
source_hashes={row['source']:digest(row['source']) for row in scanned}
(root/'precompile-source-hashes.json').write_text(json.dumps(source_hashes,indent=2))
(root/'layout-headers.json').write_text(json.dumps([dict(path=str(p),sha256=digest(p)) for p in overlay_headers],indent=2))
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
archive_replacements={archive:Path(value['packed']) for archive,value in inventory.archives.items()}
for archive,member,entry in archive_rows:
    if entry['output'] not in affected_outputs:continue
    replacement=next(output for label,_,output in jobs if label==next(row['relative'] for row in affected_rows if row['entry']['output']==entry['output']))
    inventory.replace(archive,member,replacement)
inventory.finalize_archives()
inventory.write(root/'archive-provenance-final.json')
link = [x.replace(str(native_base), str(native)) for x in raw_link]
link = [str(archive_replacements.get(x, link_replacements.get(x, x))) for x in link]
oi = link.index("-o")
link[oi + 1] = str(native / "t8-gc-g3-unique-buffer")
link += ["-Wl,-Map=" + str(root / "g3-link.map"),'-Wl,--trace','-Wl,--dependency-file='+str(root/'final-link.d')]
(root/'link-command.json').write_text(json.dumps(dict(command=link,cwd=str(upstream_build)),indent=2))
(root/'compile-jobs.json').write_text(json.dumps(jobs,indent=2,default=str))
(root/'dependency-closure.json').write_text(json.dumps(scanned,indent=2,default=str))
(root/'custom-origins.json').write_text(json.dumps(custom_records,indent=2))
run(link, "link", cwd=upstream_build)
from t8_finish_link_bank import finalize
finalize(root)
# Ensure overlay/source evidence has not changed during the build.
for header in json.loads((root/'layout-headers.json').read_text()):
    if digest(header['path'])!=header['sha256']:raise ProvenanceError('layout header changed during build')


run_dir = root / "run"
run_dir.mkdir()
(run_dir / "user-data").mkdir()
(run_dir / "sdmc:/me1").mkdir(parents=True)
layer = Path.home() / "e3-bink-diag-20261124/bankfix-20261124-0556/validation-layer/usr"
g3_env = {
    "VK_INSTANCE_LAYERS": "VK_LAYER_KHRONOS_validation",
    "VK_LAYER_PATH": str(layer / "share/vulkan/explicit_layer.d"),
    "LD_LIBRARY_PATH": str(layer / "lib/x86_64-linux-gnu") + ":" +
                       os.environ.get("LD_LIBRARY_PATH", ""),
    "XDG_DATA_HOME": str(run_dir / "user-data"),
    "SDL_AUDIO_DRIVER": "dummy",
    "SDL_VIDEODRIVER": "x11",
    "LP_NUM_THREADS": "1",
}
log = run(["xvfb-run", "-a", "-e", str(run_dir / "xvfb.log"), "-s",
           "-screen 0 1280x720x24 -extension GLX", str(native / "t8-gc-g3-unique-buffer")],
          "run", cwd=run_dir, timeout=300, extra_env=g3_env)
if "T8_G3_PASS" not in log:
    raise RuntimeError("G3 test did not pass")
vuids = sorted(set(re.findall(r"VUID-[A-Za-z0-9-]+", log)))
pre_existing_vuids = {"VUID-VkDeviceCreateInfo-pNext-pNext"}
new_vuids = [v for v in vuids if v not in pre_existing_vuids]
if new_vuids:
    raise RuntimeError(f"new validation errors: {new_vuids}")

result = {
    "pass": True,
    "validation_vuids": vuids,
    "new_validation_vuids": new_vuids,
    "closure_objects_rebuilt": len(jobs),
    "archive_members_rebuilt": sum(1 for a, m, e in archive_rows
                                   if e["output"] in affected_outputs),
    "unselected_layout_consumers": unselected_layout_consumers,
    "binary_sha256": hash_file(native / "t8-gc-g3-unique-buffer"),
    "overlay_commit": subprocess.check_output(
        ["git", "-C", project, "rev-parse", "HEAD"], text=True).strip(),
}
(root / "results.json").write_text(json.dumps(result, indent=2) + "\n")
(root / "RECIPE.txt").write_text(
    f"T8_BUILD_JOBS=2 python3 {project / 'scripts/t8_gc_link_closed_test.py'} <new-ext4-output-dir>\n"
    "Generates the overlay, rebuilds the include closure, links the G3 host test against "
    "real VMA and runs it under xvfb with VK_LAYER_KHRONOS_validation.\n")
run([sys.executable,project/'scripts/t8_verify_link_bank.py',root],'verify-map-elf',cwd=upstream_build)
print(json.dumps(result, indent=2))
