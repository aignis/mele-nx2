"""T1076: build the Switch library with the breadcrumb ring on top of the sealed NRO 89 library.

Inputs (read only): the 89 composed tree + library from the E2 worktree and the t1024
compile recipes. Output: out/t1076/ (tree copy, rebuilt objects, library, receipt).
Run from WSL: python3 scripts/t1076_library.py [--base89 DIR] [--recipes DIR]
"""
import argparse
import concurrent.futures
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

R = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument('--base89', default='/home/icasula/e2-t1062-nro89/out/t1059')
ap.add_argument('--recipes', default='/home/icasula/e1-t1024-instrumentation/out/t1024')
ap.add_argument('--out', default=str(R / 'out/t1076'))
a = ap.parse_args()
P = Path(a.base89)
B = Path(a.recipes)
O = Path(a.out)
O.mkdir(parents=True, exist_ok=True)
tree = O / 'tree'
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert shutil.disk_usage('/mnt/c').free > 20 * 1024 ** 3, 'C: below 20 GiB'

subprocess.run([sys.executable, str(R / 'tests/t1125/correlation.py')], check=True)
subprocess.run(['g++', '-std=c++17', '-O2', '-I', str(R / 'renderer/switch_videocore/diagnostics'),
                str(R / 'tests/t1125/dispatch.cpp'), '-o', str(O / 'dispatch_test')], check=True)
subprocess.run([str(O / 'dispatch_test')], check=True)

# 1. host regression first: never build a library on a failing ring
for variant, flags in (('ring_test', []), ('ring_test_tsan', ['-g', '-fsanitize=thread'])):
    subprocess.run(['g++', '-std=c++17', '-O1', '-Wall', '-Wextra', '-pthread', *flags, '-I',
                    str(R / 'renderer/switch_videocore/diagnostics'), str(R / 'tests/t1076/ring_test.cpp'),
                    '-o', str(O / variant)], check=True)
    r = subprocess.run([str(O / variant)], capture_output=True, text=True,
                       env={'TSAN_OPTIONS': 'halt_on_error=1 exitcode=66', 'PATH': '/usr/bin:/bin'})
    print(variant, r.stdout.strip(), r.stderr.strip()[-600:], flush=True)
    assert r.returncode == 0, variant + ' failed'

# 2. tree = sealed 89 tree + overlay
if tree.exists():
    shutil.rmtree(tree)
shutil.copytree(P / 'tree', tree, symlinks=True)
sys.path.insert(0, str(R / 'scripts'))
from t1076_overlay import generate  # noqa: E402
generate(tree, R)
base_tree = P / 'tree'
delta = sorted(str(f.relative_to(tree)) for f in tree.rglob('*')
               if f.is_file() and (not (base_tree / f.relative_to(tree)).exists() or sha(f) != sha(base_tree / f.relative_to(tree))))
print('DELTA', delta, flush=True)

# 3. rebuild exactly the TUs whose recorded dependencies include a changed (pre-existing) file
changed_existing = [d for d in delta if (base_tree / d).exists()]
jobs = []
for f in sorted(B.glob('*.o.json')):
    dep = B / (f.name[:-5] + '.d')
    if not dep.exists():
        continue
    deps = dep.read_text().replace('\\\n', ' ').split()[1:]
    if not any(str(B / 'tree' / d) in deps for d in changed_existing):
        continue
    name = f.name[:-5]
    c = [x.replace(str(B / 'tree'), str(tree)) for x in json.loads(f.read_text())]
    c[c.index('-o') + 1] = str(O / name)
    c[c.index('-MF') + 1] = str(O / (name + '.d'))
    jobs.append((name, c))


def build(job):
    n, c = job
    (O / (n + '.json')).write_text(json.dumps(c))
    with (O / (n + '.log')).open('w') as log:
        subprocess.run(c, stdout=log, stderr=log, check=True)
    return n


print('REBUILD', [n for n, _ in jobs], flush=True)
assert jobs, 'no TU depends on the changed files'
with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
    for n in pool.map(build, jobs):
        print('BUILT', n, flush=True)

# 4. library = sealed 89 library with those members replaced
lib = O / 'libshadps4_videocore_sw2.a'
base_lib = P / 'libshadps4_videocore_sw2.a'
shutil.copy2(base_lib, lib)
ar = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
nm = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm'
subprocess.run([ar, 'r', str(lib), *[str(O / n) for n, _ in jobs]], check=True)
subprocess.run([ar, 's', str(lib)], check=True)
with tempfile.TemporaryDirectory(dir=O) as tmp:
    subprocess.run([ar, 'x', str(lib)], cwd=tmp, check=True)
    members = {x.name: sha(x) for x in Path(tmp).iterdir()}
    syms = subprocess.run([nm, '-C', str(Path(tmp) / 'src__video_core__renderer_vulkan__vk_scheduler.cpp.o')],
                          capture_output=True, text=True, check=True).stdout
assert 'T1076Op' in syms and 'T1076RenderEnd' in syms and 'T1076Draw' in syms
base_members = json.loads((P / 'receipt.json').read_text())['members']
changed = sorted(k for k in members if base_members.get(k) != members[k])
assert set(changed) == {n for n, _ in jobs}, (changed, [n for n, _ in jobs])
nro90 = json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1098/input-receipt.json').read_text())
assert nro90['source_commit'].startswith('236bec68')
assert set(members) == set(nro90['members'])
assert {n for n,h in members.items() if h != nro90['members'][n]} == set(changed)
nro94 = json.loads(Path('/mnt/v/masseffect/me1-sw2/out/t1135/input-receipt.json').read_text())
assert nro94['source_commit'].startswith('5540155b')
assert set(members) == set(nro94['members'])
assert {n for n,h in members.items() if h != nro94['members'][n]} == set(changed)
old_tree = Path('/home/icasula/e3-t1132/out/final/tree')
source_delta = [d for d in delta if sha(old_tree/d) != sha(tree/d)]
assert set(source_delta) == {'video_core/renderer_vulkan/vk_rasterizer.cpp','t1076_breadcrumbs.h'}, source_delta
receipt = dict(
    nro94_input=nro94['source_commit'], nro94_library_sha256=nro94['library_sha256'],
    nro94_changed_members=changed, nro94_source_delta=source_delta,
    nro90_input=nro90['source_commit'], nro90_library_sha256=nro90['library_sha256'],
    nro90_changed_members=changed, isolation_file='sdmc:/switch/me1-dispatch-isolate.enable',
    task='T1140', source_commit=subprocess.run(['git', '-C', str(R), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip(), base_commit='b1aba42c', base_library_sha256=sha(base_lib), library_sha256=sha(lib),
    rebuilt=[n for n, _ in jobs], delta=delta, members=members,
    new_files={d: sha(tree / d) for d in delta},
    default_off=True, enable_file='sdmc:/switch/me1-breadcrumbs.enable',
    declared_sync='per marked op: full barrier before + 4 byte vkCmdFillBuffer + barrier to ALL_COMMANDS|HOST after; only when enabled',
    host_test='tests/t1076/ring_test.cpp PASS (12 cases, plain + TSAN, concurrent row reuse)')
(O / 'receipt.json').write_text(json.dumps(receipt, indent=2))
print('PASS library', receipt['library_sha256'], 'size', lib.stat().st_size, flush=True)
