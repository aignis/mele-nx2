"""Apply T3646's six exact fallback headers without replacing current providers."""
import hashlib, json, subprocess
from pathlib import Path
W = Path(__file__).resolve().parents[2]
U = Path('/home/icasula/e3-t5-f952-20261123/upstream')
C = 'f952ac205b8b31f52e47c37a15e0b22b9558f2aa'
relative = ['video_core/amdgpu/pm4_cmds.h', 'video_core/amdgpu/pm4_opcodes.h', 'common/uint128.h', 'video_core/buffer_cache/memory_tracker.h', 'video_core/buffer_cache/region_manager.h', 'common/adaptive_mutex.h']
base = 'renderer/base133/fallback-f952'
records = []
for path in relative:
    original = 'src/'+path
    payload = subprocess.check_output(['git', '-C', str(U), 'show', C+':'+original])
    assert payload == (U/original).read_bytes(), ('upstream checkout differs', path)
    assert b'SPDX-License-Identifier:' in payload, ('license missing', path)
    target = W/base/path; target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists(): assert target.read_bytes() == payload
    else: target.write_bytes(payload)
    records.append(dict(path=base+'/'+path, sha256=hashlib.sha256(payload).hexdigest(), upstream_commit=C, upstream_path=original, upstream_blob=subprocess.check_output(['git', '-C', str(U), 'rev-parse', C+':'+original], text=True).strip(), license_preserved=True))
(W/base/'.gitattributes').write_text('* -text\n')
pin = dict(task='T3650', recommendation='T3646', files=records, scope='Exact six-header final fallback for the two unresolved translation units. Existing include order, defines, injection and providers unchanged.')
(W/'build/noncorpus/fallback-pins.json').write_text(json.dumps(pin, indent=2)+'\n')
cfg = W/'build/noncorpus/config.json'; data = json.loads(cfg.read_text())
names = ['src__video_core__buffer_cache__buffer_cache.cpp.o', 'src__video_core__amdgpu__liverpool.cpp.o']
for row in data['sources']:
    if row['name'] in names:
        value = '-I{source}/'+base
        flags = row.setdefault('extra_flags_template', [])
        if value not in flags: flags.append(value)
        assert flags[-1] == value
data['renderer_final_fallback'] = dict(path=base, applies_to=names, position='last include', recommendation='T3646', existing_providers_replaced=False)
cfg.write_text(json.dumps(data, indent=2)+'\n')
print('PASS six pinned headers and unchanged licenses; final include layer only on the two pending units')
