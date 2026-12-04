"""Frozen control regression and comparison rejection gates; no new QEMU run."""
import copy
import json
from pathlib import Path
import compare as m

control = m.read(m.CONTROL)
assert control['eligible'] and len(control['windows']) == 3
previous = json.loads((m.ROOT/'out/t3136/matched-result.json').read_text())['telemetry']['control']
for w in previous['windows']:
    w.pop('elapsed_ms_frame', None)
current = copy.deepcopy(control)
for w in current['windows']:
    w.pop('wall_ms_frame')
assert json.loads(json.dumps(current)) == previous, 'Frozen #834 control changed'
self_comparison = m.compare(control, control, True)
assert self_comparison['eligible'] and not self_comparison['target_met']
assert not m.compare(control, control, False)['eligible']
changed = copy.deepcopy(control)
changed['windows'][0]['intervals'][0]['seconds'] += .001
assert not m.compare(control, changed, True)['eligible']
changed = copy.deepcopy(control)
changed['eligible'] = False
changed['reasons'] = ['OFF control contains diagnostic activation']
assert not m.compare(control, changed, True)['eligible']
output = dict(pass_all=True, frozen_control_exact=True, windows=[dict(index=w['index'], frames=w['frames'], coverage_s=w['seconds'], wall_ms_frame=w['wall_ms_frame'], main_ms_frame=w['main_ms_frame'], cp_ms_frame=w['cp_ms_frame']) for w in control['windows']], gates=['missing scene/identity confirmation rejected', 'different geometry rejected', 'diagnostic activation rejected', 'control self-comparison does not meet 85 ms target'])
out = m.ROOT/'out/t3149/test.json'
out.write_text(json.dumps(output, indent=2)+'\n')
print(json.dumps(output, indent=2))

