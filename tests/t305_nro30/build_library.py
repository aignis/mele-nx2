import argparse, subprocess, json, hashlib, shutil
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument('--gc', choices=['0', '1'], default='1')
ap.add_argument('--budget-mib', choices=['0', '2816', '3072'], default='0')
args = ap.parse_args()

R = Path(__file__).resolve().parents[2]
O = R / 'out/t305/library'
if O.exists():
    shutil.rmtree(O)
O.mkdir(parents=True, exist_ok=True)

B = Path('/home/icasula/e2-t272-nro27/out/t272/library-final')
m = json.loads((B / 'manifest.json').read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(B / 'libshadps4_videocore_sw2.a') == 'd17cba6b9ccb312c9c94efa9d3229c3f99d88f759cc6a59a6308c27808edb2bb'

# Apply E1 T292 overlay (buffer_cache.cpp, vk_instance.cpp, texture_cache.cpp) on exact27 overlay
subprocess.run(['python3', str(R / 'scripts/t292_overlay.py'), '--source', str(B / 'overlay'), '--output', str(O / 'overlay')], check=True)

# Apply NRO29 reduced-diagnostics patch on buffer_cache/buffer.cpp
buf_dst = O / 'overlay/src/video_core/buffer_cache/buffer.cpp'
s = buf_dst.read_text()
assert s.count('        M2::Snapshot(allocator,"destroy");') == 1
s = s.replace('        M2::Snapshot(allocator,"destroy");', '')
block = '    #ifdef __SWITCH__\n    if (result != VK_SUCCESS) (void)lift_session_failure("buffer","vmaCreateBuffer",static_cast<int32_t>(result),buffer_ci_unsafe.size,-1,alloc_ci.memoryTypeBits);\n    #endif\n'
assert s.count(block) == 2
s = s.replace(block, '')
buf_dst.write_text(s)

ar = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
lib = O / 'libshadps4_videocore_sw2.a'
shutil.copyfile(B / lib.name, lib)

flags = m['objects'][0]['command']
flags = flags[1:flags.index('-c')]
flags = ['-I' + str(R / 'renderer/switch_videocore/diagnostics'), *flags, '-DT292_BUFFER_GC=' + args.gc, '-DT292_BUDGET_MIB=' + args.budget_mib]

receipts = []
rels = [
    'buffer_cache/buffer.cpp',
    'buffer_cache/buffer_cache.cpp',
    'renderer_vulkan/vk_instance.cpp',
    'texture_cache/texture_cache.cpp',
]
for rel in rels:
    dst = O / 'overlay/src/video_core' / rel
    obj = O / ('src__video_core__' + rel.replace('/', '__') + '.o')
    c = [m['objects'][0]['command'][0], *flags, '-c', str(dst), '-o', str(obj)]
    with (O / (obj.name + '.log')).open('w') as f:
        subprocess.run(c, stdout=f, stderr=f, check=True)
    subprocess.run([ar, 'r', str(lib), str(obj)], check=True)
    receipts.append(dict(source=str(dst), sha256=sha(dst), object_sha256=sha(obj), command=c))

# Recompile platform.o (includes t8_oom_diag.cpp -> t196_buffer_diag.cpp + t272_stage_impl.h)
names = subprocess.check_output([ar, 't', str(lib)], text=True).splitlines()
member = 'platform.o'
obj = O / member
c = [m['objects'][0]['command'][0], *flags, '-c', str(R / 'renderer/switch_videocore/platform.cpp'), '-o', str(obj)]
with (O / (member + '.log')).open('w') as f:
    subprocess.run(c, stdout=f, stderr=f, check=True)
subprocess.run([ar, 'r', str(lib), str(obj)], check=True)
subprocess.run([ar, 's', str(lib)], check=True)
receipts.append(dict(source='renderer/switch_videocore/platform.cpp', object_sha256=sha(obj), command=c))

changed = [n for n in names if subprocess.check_output([ar, 'p', str(lib), n]) != subprocess.check_output([ar, 'p', str(B / lib.name), n])]
expected = [
    'src__video_core__buffer_cache__buffer.cpp.o',
    'src__video_core__buffer_cache__buffer_cache.cpp.o',
    'src__video_core__renderer_vulkan__vk_instance.cpp.o',
    'src__video_core__texture_cache__texture_cache.cpp.o',
]
assert sorted(changed) == sorted(expected), (changed, expected)

out_meta = dict(
    base_archive_sha256=m['archive_sha256'],
    archive_sha256=sha(lib),
    gc_enabled=int(args.gc),
    budget_mib=int(args.budget_mib),
    changed_members=changed,
    objects=receipts,
    diagnostic_headers={p.name: sha(p) for p in sorted((R / 'renderer/switch_videocore/diagnostics').glob('*.h'))},
)
(R / 'tests/t305_nro30/evidence/library.json').write_text(json.dumps(out_meta, indent=2) + '\n')
print('PASS library', sha(lib), flush=True)
