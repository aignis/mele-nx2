# Build & validate the isolated XXH3 DirtyScanner prototype (over drain-completion, no new cache).
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os, sys, subprocess, json, shutil, hashlib, re, struct, zlib, threading

project = Path(__file__).resolve().parents[2]
root = Path(sys.argv[1]).resolve()
assert not root.exists(), f"destination already exists: {root}"
assert str(root).startswith(str(Path.home()) + '/'), f"must build in WSL ext4 home: {root}"
root.mkdir()

base = Path.home() / 'e3-t8-videocore-20261123'
o2 = Path.home() / 'e3-t8b-o2-v2-20261123'
up = Path.home() / 'e3-t5-f952-20261123/upstream'
build = up.parent / 'build'
old = Path.home() / 'e3-t8b-nodrain-native-20261123'


env = dict(os.environ, T8_OVERLAY_ROOT=str(root), TMPDIR=str(root), T8_DRAIN_OVERLAY_INPUT=str(project / 'scripts/t8_drain_overlay.py'), T8_DRAIN_LIBRARY=str(Path.home() / 'e3-t8b-drain-v3-20261124/libshadps4_videocore_sw2.a'),
           DEVKITPRO='/opt/devkitpro', DEVKITA64='/opt/devkitpro/devkitA64')
commands = []
commands_lock = threading.Lock()

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def run(cmd, label, cwd=None, extra=None, timeout=900, expected=0):
    cmd = [str(x) for x in cmd]
    e = dict(env)
    e.update(extra or {})
    p = subprocess.run(cmd, cwd=cwd, env=e, capture_output=True, text=True, timeout=timeout)
    out = p.stdout + p.stderr
    (root / (label + '.log')).write_text(out)
    with commands_lock:
        commands.append(dict(command=cmd, cwd=str(cwd), extra=extra, exit=p.returncode))
        (root / 'commands.json').write_text(json.dumps(commands, indent=2))
        print(label, p.returncode, flush=True)
    assert p.returncode == expected, (label, out[-2400:])
    return out

# 1. Verify base O2 archive and generate real overlay (drain + dirty scanner, NO persistent cache)
run(['python3', project / 'scripts/t8_prepare_overlay.py'], 'overlay')
assert (root / 'include/t8_dirty_scanner.h').exists()
assert (root / 'include/t8_cache_io.h').exists()

# 2. Build PC real-overlay objects (with no-op PageManager, clean PC cache, -DT8_DIRTY_SCANNER_TEST)
pc = root / 'native'
pc.mkdir()
shutil.copytree(old / 'src', pc / 'src')
shutil.copy2(project / 'renderer/switch_videocore/abi/backend.cpp', pc / 'src/backend.cpp')
shutil.copy2(old / 'readback.o', pc / 'readback.o')

# Copy ONLY the overlay headers needed on PC (never Switch platform stubs like sdl_window.h/core/memory.h)
pc_inc = root / 'pc-inc'
for rel in [
    't8_dirty_scanner.h',
    't8_frame_profile.h',
    't8_cache_io.h',
    't8_cache_identity.h',
    'common/serdes.h',
    'video_core/cache_storage.h',
    'video_core/renderer_vulkan/vk_pipeline_cache.h',
    'video_core/texture_cache/image.h',
    'video_core/amdgpu/liverpool.h',
    'video_core/renderer_vulkan/vk_rasterizer.h',
    'video_core/buffer_cache/buffer_cache.h',
    'video_core/texture_cache/texture_cache.h',
]:
    dst = pc_inc / rel
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(root / 'include' / rel, dst)

shutil.copy2(project/'runtime/switch/source/lift_vc_profile.h',pc_inc/'lift_vc_profile.h')
for header in (project/'renderer/switch_videocore/include').glob('t8_*.h'):shutil.copy2(header,pc_inc/header.name)

# Write a no-op PageManager for PC so Linux mprotect traps NEVER interfere with dirty scanner tests!
(pc / 'src/page_manager_noop.cpp').write_text('''#include <bit>
#include <cstdio>
#include "video_core/page_manager.h"
#include "video_core/renderer_vulkan/vk_rasterizer.h"
namespace VideoCore {
struct PageManager::Impl { Vulkan::Rasterizer* rasterizer{}; };
PageManager::PageManager(Vulkan::Rasterizer* r) : impl(std::make_unique<Impl>(Impl{r})) {
    std::fprintf(stderr, "T8_PC_NOOP_PAGEMANAGER active (zero mprotect traps)\\n");
}
PageManager::~PageManager() = default;
void PageManager::OnGpuMap(VAddr, size_t) {}
void PageManager::OnGpuUnmap(VAddr addr, size_t size) {
    if (impl && impl->rasterizer) impl->rasterizer->GetDirtyScanner().OnUnmap(addr, size);
}
template <bool track> void PageManager::UpdatePageWatchers(VAddr, u64) const {}
template <bool track, bool read> void PageManager::UpdatePageWatchersForRegion(VAddr, RegionBits&) const {}
template void PageManager::UpdatePageWatchers<true>(VAddr, u64) const;
template void PageManager::UpdatePageWatchers<false>(VAddr, u64) const;
template void PageManager::UpdatePageWatchersForRegion<true, true>(VAddr, RegionBits&) const;
template void PageManager::UpdatePageWatchersForRegion<true, false>(VAddr, RegionBits&) const;
template void PageManager::UpdatePageWatchersForRegion<false, true>(VAddr, RegionBits&) const;
template void PageManager::UpdatePageWatchersForRegion<false, false>(VAddr, RegionBits&) const;
}
''')

prior = json.loads((old / 'commands.json').read_text())
flags = [('-O2' if x in ['-O0', '-O1', '-O3'] else x).replace(str(old), str(pc)) for x in prior[0]['command'][:-4]]
flags[1:1] = ['-O2', '-DME1_PC_PIPELINE_CACHE_OVERLAY', '-DT8_CACHE_HORIZON_TEST', '-I' + str(up / 'externals/xxhash'), '-DT8_DIRTY_SCANNER_TEST', '-I' + str(pc_inc), '-I' + str(project / 'renderer/switch_videocore/abi'), '-I' + str(project)]

pc_items = [
    ('backend', pc / 'src/backend.cpp'),
    ('liverpool', root / 'src/video_core/amdgpu/liverpool.cpp'),
    ('rasterizer', root / 'src/video_core/renderer_vulkan/vk_rasterizer.cpp'),
    ('shader_hle', root / 'src/video_core/renderer_vulkan/vk_shader_hle.cpp'),
    ('pipeline_cache', root / 'src/video_core/renderer_vulkan/vk_pipeline_cache.cpp'),
    ('pipeline_serialization', root / 'src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp'),
    ('cache_storage', root / 'src/video_core/cache_storage.cpp'),
    ('image', root / 'src/video_core/texture_cache/image.cpp'),
    ('fault_manager', up / 'src/video_core/buffer_cache/fault_manager.cpp'),
    ('buffer', root / 'src/video_core/buffer_cache/buffer_cache.cpp'),
    ('texture', root / 'src/video_core/texture_cache/texture_cache.cpp'),
    ('page_manager', pc / 'src/page_manager_noop.cpp'),
    ('videoout', up / 'src/core/libraries/videoout/driver.cpp'),
    ('presenter', up / 'src/video_core/renderer_vulkan/vk_presenter.cpp'),
    ('memory', up / 'src/core/memory.cpp'),
    ('main', old / 'src/main.cpp'),

]
pc_objs = {name: pc / (name + '.o') for name, _ in pc_items}
with ThreadPoolExecutor(max_workers=6) as ex:
    futs = [ex.submit(run, [*flags, '-c', src_path, '-o', pc_objs[name]], 'pc-' + name) for name, src_path in pc_items]
    for fut in futs:
        fut.result()

def link_pc(main_obj, out_bin, label):
    cmd = []
    replacements = {
        'CMakeFiles/shadps4.dir/src/video_core/texture_cache/image.cpp.o': str(pc_objs['image']),
        'CMakeFiles/shadps4.dir/src/video_core/cache_storage.cpp.o': str(pc_objs['cache_storage']),
        'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_pipeline_serialization.cpp.o': str(pc_objs['pipeline_serialization']),
        'CMakeFiles/shadps4.dir/src/video_core/amdgpu/liverpool.cpp.o': str(pc_objs['liverpool']),
        'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_rasterizer.cpp.o': str(pc_objs['rasterizer']),
        'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_shader_hle.cpp.o': str(pc_objs['shader_hle']),
        'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_pipeline_cache.cpp.o': str(pc_objs['pipeline_cache']),
        'CMakeFiles/shadps4.dir/src/video_core/buffer_cache/fault_manager.cpp.o': str(pc_objs['fault_manager']),
        'CMakeFiles/shadps4.dir/src/video_core/buffer_cache/buffer_cache.cpp.o': str(pc_objs['buffer']),
        'CMakeFiles/shadps4.dir/src/video_core/texture_cache/texture_cache.cpp.o': str(pc_objs['texture']),
        'CMakeFiles/shadps4.dir/src/video_core/page_manager.cpp.o': str(pc_objs['page_manager']),
        'CMakeFiles/shadps4.dir/src/core/libraries/videoout/driver.cpp.o': str(pc_objs['videoout']),
        'CMakeFiles/shadps4.dir/src/video_core/renderer_vulkan/vk_presenter.cpp.o': str(pc_objs['presenter']),
        'CMakeFiles/shadps4.dir/src/core/memory.cpp.o': str(pc_objs['memory']),
    }
    hit = set()
    for token in prior[3]['command']:
        t = token.replace(str(old), str(pc))
        for suffix, repl in replacements.items():
            if t.endswith(suffix):
                t = repl
                hit.add(suffix)
                break
        if t == str(pc / 'backend.o'):
            t = str(pc_objs['backend'])
        elif t == str(pc / 'main.o'):
            t = str(main_obj)
        elif t == str(pc / 'native-replay'):
            t = str(out_bin)
        cmd.append(t)
    assert len(hit) == len(replacements), (hit, set(replacements) - hit)
    run(cmd, label, cwd=build)


link_pc(pc_objs['main'], pc/'replay-09', 'link-09')
(root/'build-identity.json').write_text(json.dumps(dict(base='4d323e05',graph='09 generated overlay; real ABI backend; PC no-op page manager with DirtyScanner enabled',upstream='f952ac205b8b31f52e47c37a15e0b22b9558f2aa',binary_sha256=sha(pc/'replay-09')),indent=2))
print('T62_BUILD_COMPLETE',flush=True)
