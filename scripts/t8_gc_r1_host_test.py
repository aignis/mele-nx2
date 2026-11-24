"""Build and run the real deferred GPU-dirty buffer readback under ASan."""
from pathlib import Path
import hashlib
import json
import os
import shutil
import subprocess
import sys
import shlex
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
main_text = (native / "src/main.cpp").read_text()
main_text = main_text.replace("#include <unistd.h>", "#include <unistd.h>\n#include <execinfo.h>\n#include <csignal>")
main_text = main_text.replace(
    " std::setvbuf(stdout,nullptr,_IONBF,0);std::setvbuf(stderr,nullptr,_IONBF,0);",
    " std::setvbuf(stdout,nullptr,_IONBF,0);std::setvbuf(stderr,nullptr,_IONBF,0);"
    "std::signal(SIGTRAP,+[](int){void* p[64];int n=backtrace(p,64);backtrace_symbols_fd(p,n,2);::_exit(133);});")
main_text = main_text.replace(
    "g_window=window;\n  auto* memory=Core::Memory::Instance();",
    "g_window=window;std::signal(SIGTRAP,+[](int){void* p[64];int n=backtrace(p,64);"
    "backtrace_symbols_fd(p,n,2);::_exit(133);});\n  auto* memory=Core::Memory::Instance();")
main_text = main_text.replace(
    "Libraries::Kernel::RegisterTime(&symbols);\n  auto* controls=",
    "Libraries::Kernel::RegisterTime(&symbols);std::signal(SIGTRAP,+[](int){void* p[64];int n=backtrace(p,64);"
    "backtrace_symbols_fd(p,n,2);::_exit(133);});\n  auto* controls=")
(native / "src/main.cpp").write_text(main_text)

commands = json.loads((native_base / "commands.json").read_text())
common = list(commands[0]["command"])
source_index = next(i for i, item in enumerate(common) if item.endswith("/src/backend.cpp"))
flags = common[1:source_index]
flags = [x for x in flags if x not in ("-O0", "-O1", "-O2", "-O3", "-DNDEBUG")]
flags = [x.replace(str(native_base), str(native)) for x in flags]
flags[:0] = ["-I" + str(root / "include"), "-I" + str(root / "src"),
             "-DT8_BUFFER_GC_HOST_TEST", "-DME1_PC_PIPELINE_CACHE_OVERLAY", "-O1", "-g", "-fno-omit-frame-pointer",
             "-fsanitize=address"]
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

# BufferCache and Rasterizer are embedded objects. Rebuild the complete video_core
# translation-unit set (plus Core::Memory, which consumes Rasterizer) so no object
# retains the old class layout. Each command comes from the same f952 compile DB.
compile_db = json.loads((upstream_build / "compile_commands.json").read_text())
affected = [entry for entry in compile_db
            if "/src/video_core/" in entry["file"] or entry["file"].endswith("/src/core/memory.cpp")]
object_dir = native / "objects"
object_dir.mkdir()
jobs = []
link_replacements = {}
for entry in affected:
    command = shlex.split(entry["command"])
    original_source = Path(entry["file"])
    relative = original_source.relative_to(upstream / "src")
    generated = root / "src" / relative
    source = generated if generated.exists() else original_source
    output = object_dir / (str(relative).replace("/", "__") + ".o")
    source_pos = command.index(str(original_source))
    command[source_pos] = str(source)
    output_pos = command.index("-o") + 1
    command[output_pos] = str(output)
    command[1:1] = ["-I" + str(root / "include"), "-I" + str(root / "src"),
                    "-DT8_BUFFER_GC_HOST_TEST", "-DME1_PC_PIPELINE_CACHE_OVERLAY", "-O1", "-g", "-fno-omit-frame-pointer",
                    "-fsanitize=address"]
    command = [item for item in command if item not in ("-O0", "-O2", "-O3", "-DNDEBUG")]
    jobs.append((str(relative), command, output))
    link_replacements[entry["output"]] = output

def compile_affected(job):
    label, command, output = job
    proc = subprocess.run(command, cwd=upstream_build, env=env, text=True,
                          capture_output=True)
    (root / ("compile-" + label.replace("/", "__") + ".log")).write_text(
        proc.stdout + proc.stderr)
    return label, proc.returncode

with ThreadPoolExecutor(max_workers=min(12, os.cpu_count() or 4)) as pool:
    futures = [pool.submit(compile_affected, job) for job in jobs]
    failures = [result for future in as_completed(futures)
                if (result := future.result())[1] != 0]
if failures:
    raise RuntimeError(f"affected object compilation failed: {failures[:5]}")

link = [x.replace(str(native_base), str(native)) for x in commands[3]["command"]]
link[1:1] = ["-fsanitize=address", "-fno-omit-frame-pointer"]
link = [str(link_replacements.get(x, x)) for x in link]
run(link, "link", cwd=upstream_build)

run_dir = root / "run"
run_dir.mkdir()
(run_dir / "user-data").mkdir()
manifest = Path.home() / "e3-t5-f952-20261123/capture/manifest-ext4.json"
log = run(["xvfb-run", "-a", "-e", run_dir / "xvfb.log", "-s",
           "-screen 0 1280x720x24 -extension GLX", native / "native-replay",
           manifest, "0x56420000"], "run", cwd=run_dir, timeout=180,
          extra_env={"T8_FORCE_BUFFER_GC": "1", "T8B_SUBMIT_PROBE": "0",
                     "ASAN_OPTIONS": "detect_stack_use_after_return=1:halt_on_error=1",
                     "XDG_DATA_HOME": str(run_dir / "user-data"),
                     "SDL_AUDIO_DRIVER": "dummy", "SDL_VIDEODRIVER": "x11",
                     "LP_NUM_THREADS": "1"})
callbacks = log.count("T8_GC_R1_CALLBACK")
assert callbacks > 0, "forced GC produced no non-empty deferred GPU readback"
assert "AddressSanitizer" not in log and "T8B_ERROR" not in log
present = run_dir / "present-1.rgba"
reference = native_base / "color-2268/present-1.rgba"
assert present.read_bytes() == reference.read_bytes()

hash_file = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
result = {
    "pass": True,
    "callbacks": callbacks,
    "present_bytes": present.stat().st_size,
    "present_sha256": hash_file(present),
    "reference_sha256": hash_file(reference),
    "objects": {name: {"source": str(sources[name]), "sha256": hash_file(path)}
                for name, path in objects.items()},
    "affected_objects_rebuilt": len(jobs),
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
    "Builds backend/main/readback/buffer/buffer_cache from one generated header/source set, "
    "links ASan, forces the restored GC only in the host-test build, and compares full RGBA.\n")
print(json.dumps(result, indent=2))
