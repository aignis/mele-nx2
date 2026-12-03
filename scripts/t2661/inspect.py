"""Read-only inspection of exact R3 emission and inherited output objects."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys

root = Path(sys.argv[1])
out = root / 'out/t2661'
out.mkdir(exist_ok=True)
def sha(b): return hashlib.sha256(b).hexdigest()
def tool(name, *args):
    return subprocess.run(['wsl', '-d', 'Ubuntu', '--',
        '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-' + name, *args],
        capture_output=True, check=True).stdout
identity = json.loads((root / 'out/t2642/identity.json').read_text())
selected = identity['selected']['switch']
checks = {}
for name in ('lift_nro_io', 'lift_terminal_record'):
    linux = '/mnt/v/masseffect/me1-sw2/out/t2309-f3/' + name + '.o'
    actual = sha((root / ('out/t2309-f3/' + name + '.o')).read_bytes())
    assert selected[linux] == actual
    checks[name] = actual
    (out / (name + '.asm')).write_bytes(tool('objdump', '-drC', linux))
archive = '/mnt/v/masseffect/me1-sw2/out/t2642/libvideocore-t2642.a'
backend = tool('ar', 'p', archive, 'backend.cpp.o')
assert backend == (root / 'out/t2632/work/objects/backend.cpp.o').read_bytes()
checks['backend'] = sha(backend)
(out / 'backend.asm').write_bytes(tool('objdump', '-drC',
    '/mnt/v/masseffect/me1-sw2/out/t2632/work/objects/backend.cpp.o'))
(out / 'backend.symbols').write_bytes(tool('nm', '-C',
    '/mnt/v/masseffect/me1-sw2/out/t2632/work/objects/backend.cpp.o'))
elf = (root / 'out/t2642/switch.elf').read_bytes()
symbols = tool('nm', '-C', '/mnt/v/masseffect/me1-sw2/out/t2642/switch.elf').decode()
(out / 'linked-symbols.txt').write_text('\n'.join(line for line in symbols.splitlines()
    if any(key in line for key in ('Vulkan::R3::frames', 'Vulkan::R3::cp_valid_frames',
        'tee_error', 'lift_diag_enabled', 'lift_terminal_stderr', 'lift_vc_present'))))
markers = {s: {'backend_offset': backend.find(s.encode()), 'elf_offset': elf.find(s.encode())}
           for s in ('R3_COUNTERS', 'R3_OBJECT')}
recipe = json.loads((root / 'out/t2632/recipe.json').read_text())
unit = next(u for u in recipe['units'] if u['unit'] == 'backend.cpp.o')
assert not any('R3_TIMING=0' in arg for arg in unit['command'])
sources = {}
for relative in ('renderer/base133/layers/01/backend.cpp',
                 'renderer/base133/base/video_core/renderer_vulkan/r3_metrics.h'):
    path = root / 'out/t2632/work/source' / relative
    sources[relative] = {'sha256': sha(path.read_bytes())}
for name, start, end in (('lift_nro_io', 78, 146), ('lift_nro_io', 539, 578),
                         ('lift_terminal_record', 105, 111), ('overlay', 14, 30),
                         ('lift_overlay', 205, 213), ('runtime_lift', 450, 458)):
    path = root / ('out/t2309-f3/source/runtime/switch/source/' + name + '.c')
    key = name + ':' + str(start + 1)
    sources[key] = {'source_sha256': sha(path.read_bytes()),
                   'lines': path.read_text().splitlines()[start:end]}
result = dict(checks=checks, markers=markers, recipe_command=unit['command'], sources=sources,
    diagnosis='R3 stderr emission is compiled in. GFX_DIAG defaults off; tee_error then '
              'routes to transient RAM overlay/debug/original stderr, not SD ring. '
              'Critical terminal whitelist excludes R3. overlay.log is a separate writer.',
    limit='Collection has no R3 or GFX_DIAG records and no runtime-lift.log. '
          'No proof of exact runtime emission, toggle state throughout run, or loss count. '
          'Static routing explains non-persistence; missing records do not imply inactive counters.')
(out / 'evidence.json').write_text(json.dumps(result, indent=2))
print(json.dumps(dict(checks=checks, markers=markers), indent=2))
