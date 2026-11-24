"""Post-generation caller probe for 10b; no shader/cache policy changes."""
from pathlib import Path
from t8_gc_g4_overlay import _unwrap, _rewrap, _once


def instrument_caller(branch):
    if "T12Caller" in branch:
        raise RuntimeError("T12 caller probe already installed")
    for name, end, caller in [
        ("void Rasterizer::DispatchDirect() {", "\nvoid Rasterizer::DispatchIndirect(", "direct"),
        ("void Rasterizer::DispatchIndirect(", "\nu64 Rasterizer::Flush()", "indirect"),
    ]:
        before, method = branch.split(name)
        method, after = method.split(end, 1)
        get = "    const ComputePipeline* pipeline = pipeline_cache.GetComputePipeline();"
        method = _once(method, get, get + f'''
    const bool t12_trace = T12Caller::TakeReturn();
    if (t12_trace) T12Caller::Mark("{caller}", "caller_return", pipeline != nullptr);''')
        if caller == "direct":
            method = _once(method, "    if (ExecuteShaderHLE(cs, liverpool->regs, cs_program, *this)) {", '''    const bool t12_hle = ExecuteShaderHLE(cs, liverpool->regs, cs_program, *this);
    if (t12_trace) T12Caller::Mark("direct", "hle_return", t12_hle);
    if (t12_hle) {''')
        method = _once(method, "    if (!BindResources(pipeline)) {", f'''    if (t12_trace) T12Caller::Mark("{caller}", "bind_enter", -1);
    const bool t12_bound = BindResources(pipeline);
    if (t12_trace) T12Caller::Mark("{caller}", "bind_return", t12_bound);
    if (!t12_bound) {{''')
        branch = before + name + method + end + after
    return '#include "t12_caller_checkpoint.h"\n' + branch


def apply(project, root):
    pipeline = root/"src/video_core/renderer_vulkan/vk_pipeline_cache.cpp"
    pre, cond, branch, original = _unwrap(pipeline.read_text())
    # Store only a handoff flag after the already accepted durable marker;
    # all added log records are in the caller, after the real function return.
    old = '    if (t8_compute_trace) t8_compute_checkpoint("get_return", it->second.get() != nullptr);'
    branch = _once(branch, old, '''    if (t8_compute_trace) {
        t8_compute_checkpoint("get_return", it->second.get() != nullptr);
        T12Caller::NotifyReturn();
    }''')
    branch = '#include "t12_caller_checkpoint.h"\n' + branch
    rasterizer = root/"src/video_core/renderer_vulkan/vk_rasterizer.cpp"
    rp, rc, rb, ro = _unwrap(rasterizer.read_text())
    updated = instrument_caller(rb)
    pipeline.write_text(_rewrap(pre, cond, branch, original))
    rasterizer.write_text(_rewrap(rp, rc, updated, ro))
    (root/"include/t12_caller_checkpoint.h").write_bytes(
        (project/"renderer/switch_videocore/diagnostics/t12_caller_checkpoint.h").read_bytes())


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--root", type=Path, required=True, help="Fresh 10b overlay, including T3 compute probe")
    args = p.parse_args()
    apply(Path(__file__).resolve().parents[1], args.root.resolve())
