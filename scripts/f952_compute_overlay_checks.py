"""Audit security insertions in the effective generated files, before compilation."""
from pathlib import Path
import hashlib
RULES = [
 ('hle-predicate-abort','vk_rasterizer.cpp',['if (ExecuteShaderHLE(cs, liverpool->regs, cs_program, *this)) {\n        throw std::runtime_error("upstream HLE selected");']),
 ('image-predicate-abort','vk_rasterizer.cpp',['if (IsComputeImageCopy(pipeline) || IsComputeMetaClear(pipeline) ||\n        IsComputeImageClear(pipeline)) {\n        throw std::runtime_error("upstream image copy/clear selected");']),
 ('alternate-image-copy','vk_rasterizer.cpp',['throw std::runtime_error("upstream image copy selected");']),
 ('alternate-image-clear','vk_rasterizer.cpp',['throw std::runtime_error("upstream image clear selected");']),
 ('alternate-meta-clear','vk_rasterizer.cpp',['throw std::runtime_error("upstream meta clear selected");']),
 ('hle-copy-abort','vk_shader_hle.cpp',['throw std::runtime_error("upstream HLE copy selected");']),
 ('dispatch-protection','vk_rasterizer.cpp',['E3::guest->CheckFrozen();\n    E3::guest->CheckRequiredProtection();\n    cmdbuf.dispatch(cs_program.dim_x, cs_program.dim_y, cs_program.dim_z);\n    E3::guest->RecordDispatch();']),
 ('host-fallback-bound','include/video_core/buffer_cache/buffer.h',['E3::guest->RequireHost(reinterpret_cast<const void*>(src),size);']),
 ('checked-download','buffer_cache.cpp',['E3::guest->Write(copy_device_addr,download + dst_offset,copy.size);','async download outside retained compute cut','vmaInvalidateAllocation(instance.GetAllocator(),download_buffer.buffer.allocation,offset,total_size_bytes)','E3::guest->DownloadFenceReached();','download host span outside mapped extent']),
 ('compiler-boundary','vk_pipeline_cache.cpp',['ReadConst outside frozen inline cut','outside frozen inline buffer cut'])
]
def verify_effective(build):
    rows=[]
    for name, rel, needles in RULES:
        p=Path(build)/rel
        text=p.read_text(encoding='utf-8')
        if 'if(false)' in text or 'if (false)' in text: raise ValueError(f'{rel}: disabled conditional')
        for needle in needles:
            if text.count(needle)!=1: raise ValueError(f'{name}: expected one effective insertion: {needle!r}')
        rows.append(dict(name=name,path=str(p),sha256=hashlib.sha256(p.read_bytes()).hexdigest(),checked_markers=len(needles),passed=True))
    return rows
