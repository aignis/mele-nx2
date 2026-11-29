"""Build test-only derivatives from the recorded 89 compile and link commands."""
import hashlib
import json
import subprocess
from pathlib import Path

E2 = Path('/home/icasula/e2-t73-offline-reader')
BASE = E2 / 'out/t1090-final'
TEST = Path(__file__).resolve().parent
CWD = Path('/home/icasula/e3-t5-f952-20261123/build')

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def build(out):
    binding = json.loads((BASE / 'compiler-binding.json').read_text())
    driver = BASE / 'driver'
    src = E2 / 'tests/t985/produce_stage.cpp'
    assert sha(src) == binding['adapter_source_sha256']
    assert sha(driver / 'producer') == binding['producer_sha256']
    for path, digest in binding['link_inputs'].items():
        assert sha(path) == digest, path
    # Compile the actual device-independent descriptor builders from the
    # destination, stopping immediately before instance/device-dependent work.
    effective = Path('/home/icasula/e2-t1062-nro89/out/t1059/tree/src/video_core/renderer_vulkan')
    graphics = effective / 'vk_graphics_pipeline.cpp'
    compute = effective / 'vk_compute_pipeline.cpp'
    assert sha(graphics) == 'b8fb0b4055fd52a7d65ae1577af345ac6dbb9c3318a156fee4e1fbfe57cca4f6'
    assert sha(compute) == '69d9fb60865b960cf579b70665003b94f46320f75fee12749574a0e626c1f83e'
    g, c = graphics.read_text(), compute.read_text()
    table = g[g.index('static constexpr std::array LogicalStageToStageBit'):].split('};',1)[0] + '};'
    gbody = g.split('void GraphicsPipeline::BuildDescSetLayout(bool preloading) {',1)[1]
    gbody = gbody.split('    uses_push_descriptors =',1)[0]
    cbody = c[c.index('    u32 binding{};'):].split('    const vk::PushConstantRange',1)[0]
    (out/'layouts.inc').write_text(table + '\nauto graphics_layout(const auto& stages, bool preloading) {' +
                                  gbody + 'return bindings;}\nauto compute_layout(const Shader::Info* info, bool preloading) {' +
                                  cbody + 'return bindings;}\n')
    original = src.read_text()
    point = 'auto& info=*info_ptr;'
    assert original.count(point) == 1
    # Seed all inline capacity before TranslateProgram can append its first resource.
    # Value initialization of Info would otherwise clear pre-construction poison.
    source = out / 'translate.cpp'
    source.write_text(original.replace(point, point + '\n#include "seed.inc"\n'))
    for recipe, name, source_path in [
        (driver / 'build.json', 'translate', source),
        (E2 / 'out/t1104/build.json', 'compare', TEST / 'compare.cpp')
    ]:
        b = json.loads(recipe.read_text())
        cc, link = b['compile'], b['link']
        old = cc[cc.index('-o') + 1]
        obj = str(out / (name + '.o'))
        cc[cc.index('-o') + 1] = obj
        cc[cc.index('-c') + 1] = str(source_path)
        cc[cc.index('-MF') + 1] = str(out / (name + '.d'))
        cc += ['-I' + str(src.parent), '-I' + str(TEST), '-I' + str(out)]
        link[link.index(old)] = obj
        link[link.index('-o') + 1] = str(out / name)
        for cmd in [cc, link]:
            subprocess.run(cmd, cwd=CWD, check=True)

