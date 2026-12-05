"""Parser-only fixtures derived from T3567 asserted constants, NOT a recorded QEMU payload."""
from pathlib import Path
import json,sys
from read import parse
R=Path('V:/masseffect/me1-sw2') if sys.platform=='win32' else Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3579';O.mkdir(exist_ok=True)
def line(event,a,b,c,d,seq):
 return f'TERMINAL schema=1 build=INJECTED run=FIXTURE anchor=0x8001000 seq={seq} tid=7682 event={event} result=0 truncated=0 payload= a={hex(a)} b={hex(b)} c={hex(c)} d={hex(d)}\n'
s=line('mutex_failure',0xd401,0xdead0000,0x1234,0x5678,1)+line('mutex_state',0x40001234,1,7682,0x8002000,2)+line('mutex_frame',0,0xbeef0000,0x8003000,0,3)+line('mutex_trace_end',1,2,12,0,4)
p=O/'injected-format.log';p.write_text(s);r=parse(p);g=r['failures'][0];assert not g['missing'];assert (g['result'],g['mutex'],g['owner'],g['requester'],g['state'],g['captured_tid'])==(0xd401,0xdead0000,0x1234,0x5678,0x40001234,7682);assert g['frames'][0]['lr']==0x8003000
r['evidence']='Reconstructed parser fixture from asserted T3567 constants; addresses/one frame synthetic. Existing qemu.log contains only PASS summary, no numeric payload.';(O/'example.json').write_text(json.dumps(r,indent=2))
p=O/'incomplete-format.log';p.write_text(s.splitlines(True)[0]);neg=parse(p);assert 'state' in neg['failures'][0]['missing'] and 'frame_count' in neg['failures'][0]['missing'];(O/'missing-example.json').write_text(json.dumps(neg,indent=2))
r=parse(R/'out/t3567/qemu.log');assert r['missing'];(O/'existing-injected-output.json').write_text(json.dumps(r,indent=2))
r=parse(R/'out/t3555/collection/trees/0/950a732ea91cf6ba5c5aae38a816dbc8');assert not r['failures'] and r['missing'];(O/'preobserver-run.json').write_text(json.dumps(r,indent=2));print('PASS parser values, absent/truncated event set, existing QEMU output and original preobserver run; no bank repeated')
