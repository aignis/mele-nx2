"""Two durable checkpoints for the first compilation of the observed compute hash."""
from pathlib import Path
from t8_gc_g4_overlay import _unwrap, _rewrap, _once


def instrument(branch):
    if "t8_compute_checkpoint" in branch:
        raise RuntimeError("Compute checkpoints already installed")
    start = "const ComputePipeline* PipelineCache::GetComputePipeline() {"
    end = "\nbool PipelineCache::RefreshGraphicsKey()"
    before, method = branch.split(start)
    method, after = method.split(end, 1)
    method = "\n#ifdef __SWITCH__\n    bool t8_compute_trace = false;\n#endif" + method
    announcement = '        LOG_INFO(Render_Vulkan, "Compiling compute pipeline {:#x}", pipeline_hash);'
    method = _once(method, announcement, announcement +
                   "\n#ifdef __SWITCH__\n        t8_compute_trace = t8_compute_checkpoint_begin(pipeline_hash);\n#endif")
    method = _once(method, "    return it->second.get();", """#ifdef __SWITCH__
    if (t8_compute_trace) t8_compute_checkpoint("get_return", it->second.get() != nullptr);
#endif
    return it->second.get();""")
    return '#ifdef __SWITCH__\n#include "t8_compute_checkpoint.h"\n#endif\n' + before + start + method + end + after


def apply(project: Path, root: Path):
    path = root / "src/video_core/renderer_vulkan/vk_pipeline_cache.cpp"
    pre, cond, branch, original = _unwrap(path.read_text())
    path.write_text(_rewrap(pre, cond, instrument(branch), original))
    (root / "include/t8_compute_checkpoint.h").write_bytes(
        (project / "renderer/switch_videocore/diagnostics/t8_compute_checkpoint.h").read_bytes())


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Fresh generated NRO 10 overlay")
    args = parser.parse_args()
    apply(Path(__file__).resolve().parents[1], args.root.resolve())
