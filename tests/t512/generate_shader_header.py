# Recipe (from repo root):
# python3 tests/t512/generate_shader_header.py
# python3 tests/t512/build_replay.py after
# python3 tests/t512/run_replays.py after && python3 tests/t512/run_replays.py --compare
# python3 tests/t512/build_detile_test.py && python3 tests/t512/run_detile_test.py
from pathlib import Path
root = Path(__file__).resolve().parents[2]
folder = root / 'renderer/switch_videocore/nro32/include/video_core/host_shaders'
source = (folder / 'tiling.comp').read_text()
(folder / 'tiling_comp.h').write_text('#pragma once\n#include <string_view>\nnamespace HostShaders {\nconstexpr std::string_view TILING_COMP = R"shader_src(\n' + source + ')shader_src";\n}\n')
