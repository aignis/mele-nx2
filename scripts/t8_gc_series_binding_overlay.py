"""Compose E2 series/JSON and E3 fatal binding after point-2 and trace generation."""
from pathlib import Path
import hashlib,json,shutil
from t8_vma_dump_overlay import apply as json_apply
from t8_gc_trace_fatal_overlay import apply as trace_fatal_apply

def apply(project:Path,upstream:Path,root:Path):
    for rel,name in [('runtime/switch/source/lift_gc_submit.h','lift_gc_submit.h'),('renderer/switch_videocore/include/t8_gc_request.h','t8_gc_request.h')]:
        if (root/'include'/name).read_bytes()!=(project/rel).read_bytes():
            raise RuntimeError('GC series ABI/header mismatch: '+name)
    provider=(root/'src/video_core/buffer_cache/buffer_cache.cpp').read_text()
    if provider.count('extern "C" int lift_vc_gc_submit_snapshot(')!=1:
        raise RuntimeError('Expected one E3 submit snapshot provider')
    json_apply(project,upstream,root)
    trace_fatal_apply(root)
    for name in ['t8_memory_metrics.h','t8_frame_profile.h']:
        shutil.copy2(project/'renderer/switch_videocore/include'/name,root/'include'/name)
    shutil.copy2(project/'runtime/switch/source/lift_memory_metrics.h',root/'include/lift_memory_metrics.h')
    text=(root/'include/t8_buffer_fatal_diag.cpp').read_text()
    order=[text.index(x) for x in ['persist_fatal(line.data','t8_vma_json_oom(','T8::GcTrace::persist_context(','lift_session_trace_flush(0, 1)','std::abort();']]
    if order!=sorted(order):raise RuntimeError('Fatal persistence composition order')
    sources={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'include/t8_buffer_fatal_diag.cpp',root/'include/t8_gc_request.h',root/'include/lift_gc_submit.h',root/'include/t8_memory_metrics.h',root/'include/t8_vma_json.cpp',root/'include/vk_mem_alloc.h']}
    (root/'gc-series-binding.json').write_text(json.dumps({'e3_commit':'9c37e40b','gc_sample_abi':1,'gc_sample_bytes':192,'memory_event_kind':15,'memory_event_bytes':1144,'order':['point2','vma-json','gc-trace-fatal'],'sources':sources},indent=2)+'\n')
