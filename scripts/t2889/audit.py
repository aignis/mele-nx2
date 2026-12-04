"""Read-only link audit in the isolated fork; writes evidence only under --output."""
import argparse
import hashlib
import json
import platform
import subprocess
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args(); out = a.output.resolve(); root = Path.cwd()
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def command(*args): return subprocess.check_output(args, cwd=root).decode().strip()
assert not command('git','status','--porcelain','--untracked-files=no')
commit = command('git','rev-parse','HEAD')
assert command('git','merge-base','650e14ef109fb0d39bd68ba8d7af61fe459265b8',commit) == '650e14ef109fb0d39bd68ba8d7af61fe459265b8'
elf = out/'t2889-full'; mapfile = out/'t2889-full.map'; nro = out/'t2889-full.nro'
maptext = mapfile.read_text()
need = ['librexruntime.a','librexgpu-xenos.a','/libounce/lib/libnx.a','/portlibs/switch2/lib/libvulkan.a','runtime_switch.cpp.obj','switch_perf.cpp.obj','switch_crash_hooks.c.obj']
assert all(item in maptext for item in need)
assert '/libnx/' not in maptext, 'Unexpected Switch 1 platform library'
nm = command('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm','-g',str(elf))
symbols = {}
for name in ['rex_fiber_swap','rex_gpu_create','T2889ReferencePresent','vkCreateInstance']:
    matches = [line for line in nm.splitlines() if line.endswith(' T '+name)]
    assert len(matches) == 1, name
    symbols[name] = matches[0]
assert nro.read_bytes()[16:20] == b'NRO0'
readelf = command('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-readelf','-h',str(elf))
assert 'AArch64' in readelf and 'DYN (Position-Independent Executable file)' in readelf
config = (root/'app/masseffect.toml').read_bytes()
assert b'masseffect_scene_width = 960' in config and b'masseffect_scene_height = 544' in config
blob = subprocess.check_output(['git','show','650e14ef:app/masseffect.toml'],cwd=root)
assert config == blob
assets = root/'assets/game_root/default.xex'
assert not assets.exists() and not (root/'app/generated/default/sources.cmake').exists()
artifacts = [elf,mapfile,nro,out/'sdk-libs/librexruntime.a',out/'sdk-libs/librexgpu-xenos.a']
libraries = [Path(s) for s in ['/opt/devkitpro/libounce/lib/libnx.a','/opt/devkitpro/portlibs/switch2/lib/libvulkan.a','/opt/devkitpro/portlibs/switch2/lib/libouncevk.a']]
rec = dict(task='T2889', status='SWITCH2_LINK_PROVEN_NO_PHYSICAL_EXECUTION',
    fork=str(root), commit=commit, architecture='AArch64 Horizon / libounce / Cortex-A78C',executor=platform.machine(),
    compiler=command('/opt/devkitpro/devkitA64/bin/aarch64-none-elf-g++','--version').splitlines()[0],
    map_required=need, live_symbols=symbols,
    artifacts=[dict(path=str(f),bytes=f.stat().st_size,sha256=sha(f)) for f in artifacts],
    inherited_platform_libraries=[dict(path=str(f),resolved=str(f.resolve()),sha256=sha(f),coverage='Conserved by hash; no source-to-object claim') for f in libraries],
    sources=[dict(project='nebadasSwifty/masseffect-nx',commit='650e14ef109fb0d39bd68ba8d7af61fe459265b8',license='GPL-3.0 root; SDK BSD-3-Clause',authors='NebadasSwifty; SDK Tom Clay, Ben Vanik/Xenia and StevensND (THIRD_PARTY_NOTICES.md)'),dict(project='itsPLK/fastcars-recomp-nx2',commit='1bcae241733531bc3d8b8a1a02e245d849aa96f5',license='GPL-3.0',authors='itsPLK and contributors',reuse='Platform/portlibs selection and CPU target; GCC soft TLS retained, clang TLS wrappers unnecessary')],
    missing_inputs=dict(file='assets/game_root/default.xex',edition='Mass Effect USA/Europe En,Es,Pl Rev 1 Xbox 360',sha256='db14a72a5a24a57309b8c51bd0311c676b7018ca6524e3eb85fbc891c2dfc70b',also=['matching disc assets Layer0/Layer1','generated C++ app/generated/default/sources.cmake from host codegen','shader library from the same owned game data','Eden Prime Xbox 360 save and recorded forward route']),
    physical_protocol=dict(status='NOT_EXECUTED',scene='Eden Prime, same save and recorded forward route, 45-90 seconds',scene_resolution=[960,544],config_sha256=sha(root/'app/masseffect.toml'),route_tool='tools/console-test/switch_cycle.sh --route (preserved, NOT executed; FTP must use team tools/sw2_ftp instead)',samples='sdmc:/switch/masseffect-nx/t2889-present.jsonl',metrics=['successful/suboptimal vkQueuePresentKHR only; not guest D3D Swap counters','per-present tick delta frame_ms; first frame has no interval','effective CPU/GPU/memory clkrst Hz with result codes every 300 accepted frames; zero/failed clock reads invalid'],limits=['Accepted presentation cadence does not prove display scanout or GPU timestamp duration','No gameplay, physical FPS, frame time or effective-clock result yet','Mark scene/route/loading boundaries explicitly; no selection by frame costs','Stock upstream settings target Switch 1; effective Switch 2 behavior remains unverified']),
    limits=['Full SDK archive/object compilation and final symbol/map evidence; not a complete source-to-object provenance approval for every SDK dependency','Standalone probe has separate 5-source/62-dependency build-receipt.json; inherited libraries only hashed','No SD upload, FTP, console execution or game data publication'])
(out/'receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
(out/'readelf.txt').write_text(readelf+'\n')
print('PASS: AArch64 ELF/NRO, live Xenos/metrics/runtime/Vulkan symbols, platform objects and archives; no physical/game claim')
