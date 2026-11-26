# SPDX-License-Identifier: GPL-3.0-or-later
"""Patch the Switch half of the NRO 40 Liverpool overlay."""
from pathlib import Path
import sys

def transform(text):
    switch, other = text.split("\n#else\n", 1)
    switch = switch.replace('#ifdef __SWITCH__\n', '#ifdef __SWITCH__\n #include "video_core/renderer_vulkan/vk_common.h"\n#include "t351_host_import.h"\n#include <atomic>\nextern "C" { std::atomic<unsigned long long> t419_eop_finishes{0}; }\n', 1)
    eop = """#if defined(ME1_HOST_IMPORT_BUFFERS) && ME1_HOST_IMPORT_BUFFERS
                if (rasterizer) rasterizer->Finish();
#endif
                event_eop->SignalFence("""
    assert switch.count(eop) == 1
    switch = switch.replace(eop, """#if defined(ME1_HOST_IMPORT_BUFFERS) && ME1_HOST_IMPORT_BUFFERS
                if (rasterizer) { rasterizer->Finish(); t419_eop_finishes.fetch_add(1, std::memory_order_relaxed); }
#endif
                event_eop->SignalFence(""")
    release = "release_mem->SignalFence("
    assert switch.count(release) == 1
    switch = switch.replace(release, "if (rasterizer && T351::enabled) { rasterizer->Finish(); t419_eop_finishes.fetch_add(1, std::memory_order_relaxed); }\n                " + release)
    return switch + "\n#else\n" + other

if __name__ == "__main__":
    Path(sys.argv[2]).write_text(transform(Path(sys.argv[1]).read_text()))
