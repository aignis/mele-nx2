"""VMA JSON support; terminal hook composes strictly after accepted point 2."""
from pathlib import Path
import shutil,hashlib,json
from t8_vma_stats_overlay import generate_header

def support(project:Path,upstream:Path,root:Path):
    include=root/'include';include.mkdir(parents=True,exist_ok=True)
    generate_header(upstream/'externals/vma/include/vk_mem_alloc.h',include/'vk_mem_alloc.h',project)
    for name in ['t8_vma_json.h','t8_vma_json.cpp']:
        shutil.copy2(project/'renderer/switch_videocore/diagnostics'/name,include/name)
    shutil.copy2(project/'runtime/switch/source/lift_vma_json.h',include/'lift_vma_json.h')

def apply(project:Path,upstream:Path,root:Path):
    support(project,upstream,root)
    path=root/'include/t8_buffer_fatal_diag.cpp'
    if not path.is_file():raise RuntimeError('VMA JSON fatal hook requires point 2 first')
    text=path.read_text()
    old='#include "t8_buffer_fatal_diag.h"'
    assert text.count(old)==1;text=text.replace(old,old+'\n#include "t8_vma_json.h"')
    old='    buffer_fatal_fd = open("sdmc:/me1/t8-buffer-fatal.log", O_WRONLY | O_CREAT | O_APPEND, 0666);'
    assert text.count(old)==1;text=text.replace(old,old+'\n    t8_vma_json_init(allocator,budget,flags,"sdmc:/me1");')
    old='    if (buffer_fatal_fd >= 0) (void)persist_fatal(line.data, line.n);'
    assert text.count(old)==1;text=text.replace(old,old+'''\n    // Minimum terminal diagnostic is durable before optional detailed JSON work.
    if(cause==T8_BUFFER_VMA_FAILURE)(void)t8_vma_json_oom(allocator,buffer->size,result);''')
    path.write_text(text)
    path=root/'src/video_core/renderer_vulkan/vk_instance.cpp';text=path.read_text()
    old='#include <vk_mem_alloc.h>';assert text.count(old)==2
    text=text.replace(old,old+'\n#if defined(__SWITCH__) || defined(T8_BUFFER_GC_HOST_TEST)\n#include "t8_vma_json.h"\n#endif')
    old='    vmaDestroyAllocator(allocator);';assert text.count(old)==2
    text=text.replace(old,'''#if defined(__SWITCH__) || defined(T8_BUFFER_GC_HOST_TEST)
    t8_vma_json_detach(allocator); // wait for stats readers before allocator destruction
#endif
'''+old)
    path.write_text(text)

    fatal=(root/'include/t8_buffer_fatal_diag.cpp').read_text()
    assert fatal.index('if (buffer_fatal_fd >= 0) (void)persist_fatal(line.data, line.n);')<fatal.index('t8_vma_json_oom(allocator,buffer->size,result)')<fatal.index('std::abort();')
    rows={str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in [root/'include/t8_buffer_fatal_diag.cpp',root/'src/video_core/renderer_vulkan/vk_instance.cpp',root/'include/vk_mem_alloc.h']}
    (root/'vma-json-hooks.json').write_text(json.dumps({'point2_required':True,'minimum_before_json_before_abort':True,'sources':rows},indent=2)+'\n')
