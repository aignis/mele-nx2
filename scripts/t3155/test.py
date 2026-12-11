"""Reject absent bindings and corrupted existing counter reconciliation."""
import copy,json,tempfile
from pathlib import Path
import read as m
root=Path('/mnt/v/masseffect/me1-sw2/out/t3155')
r=json.loads((root/'physical-existing.json').read_text())
assert not r['eligible'] and len(r['streams'])==3
segments=next(s['observed'] for s in r['streams'] if s['kind']=='segments.json')
assert any(t['ticket']==0 and not t['complete'] and t['cpu_ns'] is None for t in segments['tickets'])
profile=next(s['observed'] for s in r['streams'] if s['kind']=='profile.json')
with tempfile.TemporaryDirectory(prefix='t3155-test-') as tmp:
    p=Path(tmp)/'same-file.profile.json';p.write_text(json.dumps(profile))
    assert not m.read(tmp)['eligible'], 'File proximity must not imply shared capture'
    broken=copy.deepcopy(profile);broken['frames'][0]['packets']+=1;p.write_text(json.dumps(broken))
    try:m.read(tmp)
    except ValueError as e:assert 'counter mismatch' in str(e)
    else:raise AssertionError('counter corruption accepted')
(root/'tests.json').write_text(json.dumps(dict(pass_all=True,physical_streams=3,ticket0_preserved=True,missing_binding_rejected=True,counter_corruption_rejected=True),indent=2)+'\n')
print('PASS physical three-stream inspection, ticket0 unknown, missing binding and corrupted counters')
