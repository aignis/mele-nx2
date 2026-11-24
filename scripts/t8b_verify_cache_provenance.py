"""Verify every archive member derives from accepted O2 or a cache-only rebuild."""
from pathlib import Path
import hashlib, json, subprocess, sys, os
root = Path(sys.argv[1]).resolve()
base = Path(os.environ['T8_DRAIN_LIBRARY'])
archive = root/'libshadps4_videocore_sw2.a'
ar = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha = lambda b: hashlib.sha256(b).hexdigest()
assert sha(base.read_bytes()) == '6f46e5fddfe79931ada4d74a9c0e0caa755b2da96753918dbea2d155b87c1ada'
def members(path):
    return subprocess.check_output([ar,'t',str(path)],text=True).splitlines()
assert members(base) == members(archive)
expected = {'backend.cpp.o','platform.o','src__video_core__cache_storage.cpp.o','src__video_core__renderer_vulkan__vk_pipeline_cache.cpp.o','src__video_core__renderer_vulkan__vk_pipeline_serialization.cpp.o'}
manifest=[]; changed=set()
for name in members(archive):
    original = subprocess.check_output([ar,'p',str(base),name])
    actual = subprocess.check_output([ar,'p',str(archive),name])
    same = original == actual
    if not same:
        changed.add(name)
        assert name in expected, name
        assert actual == (root/name).read_bytes(), name
    manifest.append(dict(member=name,base_sha256=sha(original),sha256=sha(actual),source='validated-6e3ed8d-drain' if same else 'fresh-cache-only-object'))
assert changed <= expected and len(changed) == 4, changed
for name in expected:
    assert subprocess.check_output([ar,'p',str(archive),name]) == (root/name).read_bytes(), name
for rel in ['src/video_core/buffer_cache/buffer_cache.cpp','src/video_core/texture_cache/texture_cache.cpp']:
    assert 't8_dirty' not in (root/rel).read_text()
assert not (root/'include/t8_dirty_check.h').exists()
result=dict(base_commit='6e3ed8d2fc7bc2f74eb3f1a661353d37661b4d89',preserved_v4='0007459',base_sha256=sha(base.read_bytes()),archive_sha256=sha(archive.read_bytes()),changed_members=sorted(changed),members=manifest)
(root/'provenance.json').write_text(json.dumps(result,indent=2))
print('PASS provenance: five rebuilt cache-only objects (four changed, platform identical); buffer/texture members identical to validated drain base; no dirty-check')
