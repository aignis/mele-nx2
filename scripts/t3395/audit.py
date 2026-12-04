"""Read-only N1.3 evidence extraction. No compilation or guest/corpus mutation.
Run: python scripts/t3395/audit.py --root V:/masseffect/me1-sw2
"""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument('--root', type=Path, required=True)
a = p.parse_args()
root = a.root.resolve()
out = root / 'out/t3395'
out.mkdir(parents=True, exist_ok=True)

def sha(b):
    return hashlib.sha256(b).hexdigest()

def read(path):
    return json.loads((root / path).read_text(encoding='utf-8-sig'))

def blob(commit, path):
    return subprocess.check_output(['git', '-C', str(root), 'show', commit + ':' + path])

def anchor(text, pattern):
    return [{'line': i, 'text': s.strip()} for i, s in enumerate(text.splitlines(), 1)
            if re.search(pattern, s)]

selection = read('out/t3264/link-selection.json')['selected']['switch']
thor_manifest = read('out/t2592-thor-01/thor-manifest.json')
thor_sha = sha((root / 'out/t2592-thor-01/thor.elf').read_bytes())
assert thor_sha == '7a8dacd62e526a9ea51b95b0f6fe5ab1981dfb465adab15ed7c627317903276c'
thor_map = (root / 'out/t2592-thor-01/thor.map').read_text()
for path in ('out/t2423-audio-order/code_124.o', 'out/t2354-f41/thor/code_135.o'):
    assert 'LOAD /mnt/v/masseffect/me1-sw2/' + path in thor_map
    entry = next(x for x in thor_manifest['retained_inputs'] if x['path'].endswith('/' + path))
    assert sha((root / path).read_bytes()) == entry['sha256']
names = ('lift_audio', 'lift_videoout', 'lift_pm4_queue', 'lift_hle_io',
         'sw_gnm_driver', 'libvideocore', 'code_124.o', 'code_135.o', 'lift_spin_yield')
objects = []
for path, expected in selection.items():
    if not any(n in path for n in names):
        continue
    rel = path.split('/me1-sw2/', 1)[1]
    local = root / rel
    actual = sha(local.read_bytes())
    assert actual == expected, rel
    objects.append({'path': rel, 'sha256': actual, 'selection_match': True})

sources = []
for name in ('lift_audio_core', 'lift_audio3d', 'lift_hle_io', 'lift_videoout',
             'lift_pm4_queue', 'lift_spin_yield'):
    receipt = 'out/t2309-f3/' + name + '.o.receipt.json'
    r = read(receipt)
    for s in r['sources']:
        if s.get('origin') != 'git':
            continue
        data = blob(s['commit'], s['git_path'])
        assert sha(data) == s['sha256_before'], s['git_path']
        sources.append({'receipt': receipt, 'commit': s['commit'], 'path': s['git_path'],
                        'sha256': sha(data), 'source_blob_match': True,
                        'anchors': anchor(data.decode(), r'atomic|mutex|label_|audio_act_|sceAudioOut|spin_native|isb')})
r = read('out/t3192-build/lift_audio_sw2.o.receipt.json')
s = r['sources'][0]
data = blob(s['commit'], s['git_path'])
assert sha(data) == s['sha256_before']
sources.append({'receipt': 'out/t3192-build/lift_audio_sw2.o.receipt.json',
                'commit': s['commit'], 'path': s['git_path'], 'sha256': sha(data),
                'source_blob_match': True,
                'anchors': anchor(data.decode(), r'atomic|producer_mutex|ring_|played|stop_requested')})

delta = read('out/t2423-audio-order/delta.json')
audio = []
code = (root / 'out/t2423-audio-order/code_124.s').read_text()
for s in delta['sites']:
    assert s['after'] in code, s['pc']
    audio.append({k: s[k] for k in ('pc', 'role', 'width', 'offset')})

guest = {}
for chunk, pcs in {'code_135': ['6a2953','6a2980','6a29b8','6a29bc','6a29c7','6a29d1','6a29d4','6a29d8'],
                   'code_216': ['cab1ce','cb0364','cb0384','cb0411','cb0428','cb0500']}.items():
    path = root / ('out/t2354-f41/sources/' + chunk + '.s')
    text = path.read_text()
    rows = []
    for pc in pcs:
        m = re.search(r'(?m)^\s*// 0x' + pc + r':[^\n]*', text)
        assert m, pc
        start = text.rfind('\n.globl _fn_', 0, m.start())
        f = re.search(r'(?m)^_fn_(0x[0-9a-f]+):', text[max(0,start):m.start()])
        pos = m.start()
        rows.append({'pc':'0x'+pc, 'line':text.count('\n',0,pos)+1,
                     'function': f.group(1) if f else None,
                     'excerpt': text[pos:pos+950].split('\n\n')[0]})
    guest[chunk] = {'sha256': sha(path.read_bytes()), 'sites': rows}

cp_receipt = 'out/t3204/src__video_core__amdgpu__liverpool.cpp.o.receipt.json'
s = read(cp_receipt)['sources'][0]
data = blob(s['commit'], s['git_path'])
assert sha(data) == s['sha256_before']
sources.append({'receipt': cp_receipt, 'commit': s['commit'], 'path':s['git_path'],
                'sha256':sha(data), 'source_blob_match':True,
                'anchors':anchor(data.decode(),r'EventWriteEop|ReleaseMem|WriteData|WaitRegMem|atomic_thread_fence|TryWriteBacking|DeferPriorityOperation')})
# Check the member really present in the selected ar, rather than a loose object.
archive = (root / 'out/t3216/libvideocore-t3216.a').read_bytes()
pos, names, member_hash = 8, b'', None
while pos + 60 <= len(archive):
    header = archive[pos:pos+60]
    name = header[:16].decode().strip()
    size = int(header[48:58])
    payload = archive[pos+60:pos+60+size]
    pos += 60 + size + size % 2
    if name == '//':
        names = payload
    elif name.startswith('/') and name[1:].isdigit():
        name = names[int(name[1:]):].split(b'/\n',1)[0].decode()
    if name == 'src__video_core__amdgpu__liverpool.cpp.o':
        member_hash = sha(payload)
cp_selection = read('out/t3216/graphic-selection.json')['objects'][0]
assert member_hash == cp_selection['sha256']
assert member_hash == sha((root / 'out/t3204/src__video_core__amdgpu__liverpool.cpp.o').read_bytes())
gnm_unit = next(u for u in read('out/t1958-rebuild/final-unit-results.json')['units']
                if u.get('object') == 'sw_gnm_driver.o')
assert gnm_unit['candidate_sha256'] == sha((root / 'out/t1958-rebuild/objects/runtime/sw_gnm_driver.o').read_bytes())
gnm_data = blob(gnm_unit['commit'], 'runtime/bare/gnm/gnm_driver.c')
renderer = {}
for path in ('renderer/base133/layers/09/liverpool.cpp','renderer/base133/base/t662_eos.h'):
    data = blob('1157470b', path)
    renderer[path] = {'commit':'1157470b', 'sha256':sha(data),
        'qualification':'design snapshot; not proof of selected archive member source',
        'anchors':anchor(data.decode(), r'EventWriteEop|ReleaseMem|WriteData|WaitRegMem|atomic_thread_fence|TryWriteBacking|DeferPriorityOperation')}

result = {'task':'T3395','status':'STATIC_INVENTORY_FOR_MANDATORY_REVIEW',
          'thor_sha256':thor_sha, 'thor_corpus_checked_against_map':True,
          'objects':objects,'sources':sources,'audio_guest_sites':audio,'guest':guest,
          'renderer_design':renderer, 'selected_cp_member_sha256':member_hash,
          'switch_gnm':{'producer_record':'out/t1958-rebuild/final-unit-results.json',
                        'commit':gnm_unit['commit'], 'status':gnm_unit['status'],
                        'source_blob_sha256':sha(gnm_data),
                        'qualification':'generated source transformation not revalidated here',
                        'anchors':anchor(gnm_data.decode(),r'label_|atomic|IT_EVENT_WRITE|IT_RELEASE_MEM|IT_WRITE_DATA')},
          'limitations':['No dynamic address/producer-consumer alias trace was acquired.',
                         'Source/blob equality and selected object hashes are distinct checks; inherited object provenance is not upgraded.',
                         'No barrier implementation, performance result or hito #127 completion claimed.']}
(out / 'evidence.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps({'status':result['status'],'selected_objects_verified':len(objects),
                  'receipt_sources_verified':len(sources),'audio_guest_sites_verified':len(audio),
                  'output':str(out / 'evidence.json')}))
