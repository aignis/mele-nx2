import datetime
import hashlib
import json
import shutil
import subprocess
from pathlib import Path


REPO = Path(__file__).resolve().parents[2]
OUT = Path("V:/masseffect/me1-sw2/out/t2145-sampler-contract")
META = REPO / "metadata/t2145"
SOURCE = Path("V:/masseffect/me1-sw2/out/t2118-ir-contract/candidate")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


result = json.loads((META / "result.json").read_text())
if result["status"] != "PASS_BOUNDED_NOT_READY":
    raise SystemExit("T2145 directed result is not publishable")

preserved = []
for relative in (
    Path("shader_recompiler/resource.h"),
    Path("video_core/renderer_vulkan/vk_pipeline_serialization.cpp"),
):
    source = SOURCE / relative
    target = OUT / "candidate" / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    preserved.append(
        {
            "path": f"out/t2145-sampler-contract/candidate/{relative.as_posix()}",
            "sha256": sha256(target),
        }
    )

evidence = []
for path in sorted(OUT.rglob("*")):
    if path.is_file() and path.name != "delivery.json":
        evidence.append(
            {
                "path": f"out/t2145-sampler-contract/{path.relative_to(OUT).as_posix()}",
                "sha256": sha256(path),
                "bytes": path.stat().st_size,
            }
        )

reused = []
for relative in (
    Path("metadata/t2118/pipeline-cfg-host-result.json"),
    Path("metadata/t2118/compile-results.json"),
):
    path = REPO / relative
    reused.append({"path": relative.as_posix(), "sha256": sha256(path)})

receipt = {
    "task": "T2145",
    "status": "DONE_BOUNDED_CANDIDATE_NOT_READY",
    "ready": False,
    "integrable": False,
    "branch": "entrega/t2118-ir-contract",
    "starting_commit": "965df563",
    "source_commit_before_receipt": subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=REPO, text=True
    ).strip(),
    "production_modified": False,
    "correction": {
        "serializer_rejects": (
            "DisableAnisoIfSingleLod when post_op_tsharp_dw3_off is not in "
            "[0, srt_info.flattened_bufsize_dw)"
        ),
        "unknown_location": 65535,
        "runtime_guard": "invalid metadata returns a zero/null sampler without reading flatbuf",
        "valid_preserved": "last in-range index and non-indexed post-op",
        "serializer_validation_sites": 2,
    },
    "verification": {
        "valid_preserved": 2,
        "invalid_rejected": 2,
        "host_asan_ubsan": "PASS",
        "switch_serializer_compile": "PASS",
        "ir_regressions": "REUSED_T2118_NOT_RERUN",
        "ir_cases": 11,
        "three_pass_switch_compile": "REUSED_T2118_NOT_RERUN",
    },
    "preserved_sources": preserved,
    "evidence": evidence,
    "reused_evidence": reused,
    "limits": result["limits"],
    "pending_coverage": [
        "Archive byte roundtrip and corrupt-length fuzzing",
        "Remaining effective renderer consumers and sampler-image association",
        "Submission-ticket lifetime",
        "Renderer/game-shader and physical equivalence",
    ],
    "utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
}
encoded = json.dumps(receipt, indent=2) + "\n"
(META / "delivery.json").write_text(encoded)
(OUT / "delivery.json").write_text(encoded)
print("T2145_DELIVERY_READY_NOT_INTEGRABLE")
