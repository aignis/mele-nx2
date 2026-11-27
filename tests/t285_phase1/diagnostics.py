"""Prepare one real portable diagnostic core and explicit Linux providers."""
from pathlib import Path
import hashlib,json,re,shutil

def prepare_diagnostics(root,out,overlay,items):
    here=root/'tests/t285_phase1'
    for name in ['linux_diagnostics.h','linux_diagnostics.cpp']:shutil.copyfile(here/name,overlay/name)
    current=Path('/home/icasula/e2-integration-me1/runtime/switch/source')
    for name in ['lift_session.c','lift_session.h']:shutil.copyfile(current/name,overlay/name)
    # Keep existing POSIX reserve/write/fatal implementation. Only the public
    # identity names are private to diagnostics (compile-time rename in C TU).
    for name in ['t8_oom_diag.cpp','t196_buffer_diag.cpp','t272_stage_impl.h']:
        path=overlay/name;text=path.read_text()
        text=text.replace('"../../../runtime/switch/source/lift_session.h"','"lift_session.h"')
        text=text.replace('"/home/icasula/e2-integration-me1/runtime/switch/source/lift_session.h"','"lift_session.h"')
        text=text.replace('lift_session_build()','t590_diag_build()').replace('lift_session_run()','t590_diag_run()')
        text=text.replace('t8_oom_test_tick_freq','t590_clock_frequency').replace('t8_oom_test_tick','t590_clock_tick')
        path.write_text(text)
    # t8_oom_diag.cpp includes T196, which includes T272: exactly one provider TU.
    (overlay/'linux_diagnostic_core.cpp').write_text('#include "linux_diagnostics.h"\n#include "t8_oom_diag.cpp"\n')
    for rel in ['video_core/renderer_vulkan/vk_scheduler.cpp','video_core/renderer_vulkan/vk_master_semaphore.cpp','video_core/renderer_vulkan/vk_rasterizer.cpp','video_core/renderer_vulkan/vk_instance.cpp']:
        path=overlay/rel;text=path.read_text()
        if '#include "linux_diagnostics.h"' not in text:text='#include "linux_diagnostics.h"\n'+text
        if path.name=='vk_scheduler.cpp':
            duplicate='    if (submit_result == vk::Result::eErrorDeviceLost) t33_fatal("vkQueueSubmit",static_cast<int32_t>(submit_result));\n#ifndef __SWITCH__\n    if (submit_result == vk::Result::eErrorDeviceLost) T514::DeviceLost(instance.GetDevice(), instance.GetGraphicsQueue(), "submit");\n#endif'
            replacement='    if (submit_result == vk::Result::eErrorDeviceLost) t33_fatal("vkQueueSubmit",static_cast<int32_t>(submit_result));'
            assert text.count(duplicate)==1
            text=text.replace(duplicate,replacement,1)
        if path.name=='vk_master_semaphore.cpp':
            # Preserve DeviceLost/fatal handling in the ARM64 arena path.
            text=re.sub(r'#ifdef __SWITCH__\n(?P<body>[ \t]*if\([^\n]*t33_fatal[^\n]*)',r'#if defined(__SWITCH__) || defined(T285_ARENA)\n\g<body>',text)
        path.write_text(text)
    for name in ['linux_diagnostic_core.cpp','linux_diagnostics.cpp','lift_session.c']:
        value=str(overlay/name)
        if value not in items:items.append(value)
    assert all(not str(x).endswith(('/t8_oom_diag.cpp','/t196_buffer_diag.cpp')) for x in items)
    (out/'diagnostic-providers.json').write_text(json.dumps({'cpp_sources':[str(overlay/'linux_diagnostic_core.cpp'),str(overlay/'linux_diagnostics.cpp')],
        'c_source':str(overlay/'lift_session.c'),'c_defines':['lift_session_build=t590_diag_build','lift_session_run=t590_diag_run'],
        'session_input_sha256':hashlib.sha256((current/'lift_session.c').read_bytes()).hexdigest(),
        'cache_identity':'lift_session_build remains undefined; diagnostic identity is separate'},indent=2))
