"""Run under Linux in the isolated fork; creates no game code or game assets.

python3 tools/switch2/build.py --output /mnt/v/masseffect/me1-sw2/out/t2889
Object intermediates live in /tmp/me1-build/t2889; final ELF/map/NRO on V:.
"""
import argparse
import hashlib
import json
import os
import shlex
import subprocess
import time
from pathlib import Path

p = argparse.ArgumentParser(description=__doc__)
p.add_argument('--output', type=Path, required=True)
a = p.parse_args()
root = Path(__file__).resolve().parents[2]
out = a.output.resolve(); out.mkdir(parents=True, exist_ok=True)
obj = Path('/tmp/me1-build/t2889'); obj.mkdir(parents=True, exist_ok=True)
dk = Path('/opt/devkitpro'); cc = str(dk / 'devkitA64/bin/aarch64-none-elf-g++')
os.environ['DEVKITPRO'] = str(dk)
def run(cmd):
    print(shlex.join(map(str, cmd)), flush=True)
    subprocess.run(list(map(str, cmd)), cwd=root, check=True)
def git(*args): return subprocess.check_output(['git', *args], cwd=root).decode().strip()
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
commit = git('rev-parse', 'HEAD')
assert not git('status', '--porcelain', '--untracked-files=no')
sources = ['tools/switch2/probe.cpp', 'sdk/src/core/fiber_switch.cpp', 'sdk/src/core/clock_posix.cpp', 'sdk/src/core/mutex.cpp', 'sdk/src/graphics/format/ucode.cpp']
# Select the same libounce/OunceVK roots and Cortex-A78C target as Fastcars
# 1bcae241 switch2/cmake/switch2-clang.cmake. Keep GCC because this fork's
# SDK supports GCC and uses -mtp=soft TLS; Fastcars' clang TLS wrappers are
# intentionally unnecessary here. Do not mix libnx's crt0 with libounce.
flags = ['-std=gnu++23','-O2','-g1','-mcpu=cortex-a78c+crypto','-mtp=soft','-ftls-model=local-exec','-fPIE','-ffunction-sections','-fdata-sections','-D__SWITCH__','-D__SWITCH2__','-D_GNU_SOURCE','-DFMT_HEADER_ONLY','-ffp-contract=off','-fno-strict-aliasing']
for inc in ['libounce/include','portlibs/switch2/include','portlibs/switch/include']:
    flags += ['-isystem',str(dk / inc)]
for inc in ['sdk/include','sdk/switch_compat','sdk/thirdparty/fmt/include','sdk/thirdparty/simde','sdk/thirdparty/spdlog/include','sdk/thirdparty/tomlplusplus/include']:
    flags += ['-I',str(root / inc)]
manifest = dict(task='T2889', fork_commit=commit, base='650e14ef109fb0d39bd68ba8d7af61fe459265b8', compiler=subprocess.check_output([cc,'--version']).decode().splitlines()[0], objects=[], source_bindings=[], libraries=[], start=time.time(), physical_execution=False, limits=['Standalone runtime and Vulkan transfer backend only; not full SDK/native renderer or game validation','System libraries conserved by hash; no source-to-object accreditation for inherited archives'])
for name in sources:
    raw = (root / name).read_bytes()
    blob = subprocess.check_output(['git','show',commit+':'+name],cwd=root)
    assert raw == blob, name
    manifest['source_bindings'].append(dict(path=name,sha256=hashlib.sha256(raw).hexdigest(),blob_sha256=hashlib.sha256(blob).hexdigest()))
    target = obj / (Path(name).stem + '.o'); dep = target.with_suffix('.d')
    cmd = [cc,*flags,'-MMD','-MF',str(dep),'-c',name,'-o',str(target)]
    run(cmd)
    headers = []
    for item in shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1]):
        path = Path(item); path = path if path.is_absolute() else root / path
        rec = dict(path=str(path),sha256=sha(path))
        if path.is_relative_to(root):
            rel = path.relative_to(root).as_posix()
            b = subprocess.run(['git','show',commit+':'+rel],cwd=root,capture_output=True)
            if b.returncode == 0:
                rec['blob_sha256'] = hashlib.sha256(b.stdout).hexdigest()
                assert rec['blob_sha256'] == rec['sha256']
            else: rec['coverage'] = 'Fetched dependency; hashed, not tracked in fork'
        headers.append(rec)
    manifest['objects'].append(dict(path=str(target),sha256=sha(target),source=name,command=cmd,headers=headers))
libs = [dk/'portlibs/switch2/lib/libvulkan.a',dk/'libounce/lib/libnx.a',dk/'portlibs/switch/lib/libexpat.a',dk/'portlibs/switch/lib/libzstd.a',dk/'portlibs/switch/lib/libz.a']
for path in libs: manifest['libraries'].append(dict(path=str(path),sha256=sha(path)))
elf = out/'t2889-runtime-vulkan.elf'; mapfile = out/'t2889-runtime-vulkan.map'
run([cc,*flags,'-specs='+str(dk/'libounce/switch.specs'),*[v['path'] for v in manifest['objects']],'-L'+str(dk/'libounce/lib'),'-L'+str(dk/'portlibs/switch2/lib'),'-L'+str(dk/'portlibs/switch/lib'),'-Wl,-Map='+str(mapfile),'-Wl,--gc-sections','-Wl,--no-relax','-Wl,--start-group','-lvulkan','-lnx','-lexpat','-lzstd','-lz','-pthread','-lm','-Wl,--end-group','-o',str(elf)])
maptext = mapfile.read_text()
assert '/libnx/' not in maptext, 'Switch 1 archive/object leaked into link'
assert '/libounce/lib/' in maptext and '/portlibs/switch2/lib/libvulkan.a' in maptext
for v in manifest['objects']: assert v['path'] in maptext
run([dk/'tools/bin/nacptool','--create','T2889 Runtime Vulkan','E4 / NebadasSwifty / ReXGlue / Xenia','0.1',out/'t2889.nacp'])
stripped = obj/'stripped.elf'; run([dk/'devkitA64/bin/aarch64-none-elf-strip','-o',str(stripped),str(elf)])
run([dk/'tools/bin/elf2nro',stripped,out/'t2889-runtime-vulkan.nro','--nacp='+str(out/'t2889.nacp')])
assert git('rev-parse','HEAD') == commit and not git('status','--porcelain','--untracked-files=no')
for v in manifest['source_bindings']: assert sha(root/v['path']) == v['sha256']
for v in manifest['objects']:
    assert sha(v['path']) == v['sha256']
    for h in v['headers']: assert sha(h['path']) == h['sha256']
for v in manifest['libraries']: assert sha(v['path']) == v['sha256']
manifest.update(status='LINKED_PARTIAL_DIAGNOSTIC_NOT_PHYSICALLY_TESTED',end=time.time(),artifacts=[dict(path=str(f),bytes=f.stat().st_size,sha256=sha(f)) for f in [elf,mapfile,out/'t2889-runtime-vulkan.nro']])
(out/'build-receipt.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('PASS standalone Switch 2 link/map; not full game; no SD/FTP execution')
