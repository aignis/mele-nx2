import hashlib
import json
import subprocess
import time
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
OUT = Path("V:/masseffect/me1-sw2/out/t2145-sampler-contract")
META = REPO / "metadata/t2145"
OUT.mkdir(parents=True, exist_ok=True)
META.mkdir(parents=True, exist_ok=True)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def wsl_path(path: Path) -> str:
    drive = path.drive[0].lower()
    rest = path.resolve().as_posix()[3:]
    return f"/mnt/{drive}/{rest}"


def run_linux(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["wsl", "-d", "Ubuntu", "--", *command],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )


previous = json.loads((REPO / "metadata/t2118/sampler-boundary-result.json").read_text())
host_command = list(previous["command"])
old_source = "/mnt/v/masseffect/me1-sw2/out/t2118-ir-contract/sampler_boundary.cpp"
host_command[host_command.index(old_source)] = wsl_path(REPO / "scripts/t2145/sampler_contract.cpp")
host_command[host_command.index("/tmp/me1-build/t2118-sampler/sampler_boundary")] = (
    "/tmp/me1-build/t2145-sampler/sampler_contract"
)
run_linux(["mkdir", "-p", "/tmp/me1-build/t2145-sampler"])
started = time.monotonic()
compiled = run_linux(host_command)
(OUT / "host-compile.log").write_text(compiled.stdout)
executed = None
if compiled.returncode == 0:
    executed = run_linux(
        [
            "env",
            "ASAN_OPTIONS=detect_leaks=0:abort_on_error=1",
            "/tmp/me1-build/t2145-sampler/sampler_contract",
        ]
    )
    (OUT / "host-run.log").write_text(executed.stdout)

cache_previous = json.loads((REPO / "metadata/t2118/cache-compile-result.json").read_text())
switch_command = list(cache_previous["command"])
switch_command[switch_command.index("/tmp/me1-build/t2118-cache/serialization.o")] = (
    "/tmp/me1-build/t2145-sampler/serialization.o"
)
switch_compiled = run_linux(switch_command)
(OUT / "switch-serializer-compile.log").write_text(switch_compiled.stdout)

resource = Path("V:/masseffect/me1-sw2/out/t2118-ir-contract/candidate/shader_recompiler/resource.h")
serializer = Path(
    "V:/masseffect/me1-sw2/out/t2118-ir-contract/candidate/"
    "video_core/renderer_vulkan/vk_pipeline_serialization.cpp"
)
serializer_text = serializer.read_text()
result = {
    "task": "T2145",
    "ready": False,
    "production_modified": False,
    "candidate_base": "T2118@965df563",
    "contract": {
        "indexed_post_op": "DisableAnisoIfSingleLod",
        "valid_index": "0 <= post_op_tsharp_dw3_off < srt_info.flattened_bufsize_dw",
        "invalid_index": "post_op_tsharp_dw3_off >= srt_info.flattened_bufsize_dw",
        "unknown_location": 65535,
        "invalid_runtime_result": "zero/null sampler without flattened buffer access",
    },
    "tests": {
        "valid_preserved": 2,
        "invalid_rejected": 2,
        "host_compile_exit_code": compiled.returncode,
        "host_run_exit_code": None if executed is None else executed.returncode,
        "host_output": None if executed is None else executed.stdout.strip(),
        "switch_serializer_compile_exit_code": switch_compiled.returncode,
        "serializer_validation_sites": serializer_text.count(
            "ValidateSamplerPostOpLocations(samplers, srt_info.flattened_bufsize_dw)"
        ),
        "asan_ubsan": True,
    },
    "reused_without_rerun": {
        "ir_evidence": "metadata/t2118/pipeline-cfg-host-result.json",
        "ir_cases": 11,
        "three_pass_compile": "metadata/t2118/compile-results.json",
    },
    "sha256": {
        "resource_h": sha256(resource),
        "serializer_cpp": sha256(serializer),
        "fixture": sha256(REPO / "scripts/t2145/sampler_contract.cpp"),
    },
    "limits": [
        "No byte-level Archive roundtrip or corrupt-length fuzzing was run",
        "No remaining effective renderer consumer compilation was run",
        "Sampler-image association, submission-ticket lifetime and renderer equivalence remain open",
        "Candidate remains isolated under out/t2118-ir-contract/candidate; production is unchanged",
    ],
    "seconds": round(time.monotonic() - started, 3),
}
if (
    compiled.returncode != 0
    or executed is None
    or executed.returncode != 0
    or switch_compiled.returncode != 0
    or result["tests"]["serializer_validation_sites"] != 2
):
    result["status"] = "FAIL"
else:
    result["status"] = "PASS_BOUNDED_NOT_READY"

encoded = json.dumps(result, indent=2) + "\n"
(OUT / "result.json").write_text(encoded)
(META / "result.json").write_text(encoded)
print(result["status"])
raise SystemExit(0 if result["status"] == "PASS_BOUNDED_NOT_READY" else 1)
