"""Verify every archive member derives from accepted O2 or a cache-only rebuild."""
from pathlib import Path
import hashlib, json, subprocess, sys
root = Path(sys.argv[1]).resolve()
base = Path.home()/'e3-t8b-o2-v2-20261123/libshadps4_videocore_sw2.a'
archive = root/'libshadps4_videocore_sw2.a'
ar = '/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar'
sha = lambda b: hashlib.sha256(b).hexdigest()
assert sha(base.read_bytes()) == '9bf40f05cabf0ba042785d38c14688000f1c505892921e511850ae9eeff8427f'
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
    manifest.append(dict(member=name,base_sha256=sha(original),sha256=sha(actual),source='accepted-32039a12-O2' if same else 'fresh-cache-only-object'))
assert changed <= expected and len(changed) == 4, changed
for name in expected:
    assert subprocess.check_output([ar,'p',str(archive),name]) == (root/name).read_bytes(), name
for rel in ['src/video_core/buffer_cache/buffer_cache.cpp','src/video_core/texture_cache/texture_cache.cpp']:
    assert 't8_dirty' not in (root/rel).read_text()
assert not (root/'include/t8_dirty_check.h').exists()
helper_source=(root/'src/video_core/cache_storage.cpp').read_text()
a=helper_source.index('bool t8_use_archive() {')
b=helper_source.index('\n}',a)+2
helper=helper_source[a:b]
assert 'return EmulatorSettings.IsPipelineCacheArchived();' in helper
assert 'return t8_use_archive();' not in helper
probe=root/'cache-mode-test.cpp'
probe.write_text('#include <cstdlib>\nstruct Settings { bool value; bool IsPipelineCacheArchived(){return value;} } EmulatorSettings;\n'+helper+'\nint main(){unsetenv("ME1_T8_CACHE_DIR");EmulatorSettings.value=false;if(t8_use_archive())return 1;EmulatorSettings.value=true;if(!t8_use_archive())return 2;setenv("ME1_T8_CACHE_DIR","test",1);if(t8_use_archive())return 3;}\n')
subprocess.run(['g++','-O2',str(probe),'-o',str(root/'cache-mode-test')],check=True)
subprocess.run([str(root/'cache-mode-test')],check=True,timeout=5)
result=dict(base_commit='32039a12',preserved_v4='0007459',base_sha256=sha(base.read_bytes()),archive_sha256=sha(archive.read_bytes()),changed_members=sorted(changed),members=manifest)
(root/'provenance.json').write_text(json.dumps(result,indent=2))
print('PASS provenance: five rebuilt cache-only objects (four changed, platform identical); buffer/texture members identical to accepted O2')
