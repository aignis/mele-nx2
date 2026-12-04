from pathlib import Path
import hashlib,json,struct
from classify import classifier,analyze,events
R=Path('/mnt/v/masseffect/me1-sw2/out');O=R/'t3100';protected,criterion=classifier()
for words,want in [([],False),([0x80000000],True),([0xc0021000,0x68750001,0x31303041,0],True),([0xc0011000,0x68750002,0],True),([0xc0001000,0x68750001],False),([0xc0021000,0x68750001,0],False),([0xc0011000,0x1234,0],False),([0xc0005800,0],False)]:
 assert protected(struct.pack('<'+'I'*len(words),*words))==want,(words,want)
x=json.loads((R/'t3077/latest.json').read_text());p=Path(x['directory'])/'admission.bin.partial';assert hashlib.sha256(p.read_bytes()).hexdigest()==x['capture_sha256']
a=analyze(p,dict(capture_sha256=x['capture_sha256'],scene='SYNTHETIC_T3077'));assert a['overlap_candidates']==2 and a['complete_admission_count']==4;assert [e['ticket'] for e in a['rows']]==[1,2,3,4];(O/'admission-fixture-result.json').write_text(json.dumps(a,indent=2))
missing=Path(x['directory'])/'missing-scene.bin.partial';a=analyze(missing,dict(capture_sha256=hashlib.sha256(missing.read_bytes()).hexdigest(),scene='SYNTHETIC_MISSING'));assert a['overlap_candidates']==0
for p in [Path(x['directory'])/'loss.bin.partial']:
 try:analyze(p,dict(capture_sha256=hashlib.sha256(p.read_bytes()).hexdigest(),scene='SYNTHETIC_LOSS'))
 except AssertionError:pass
 else:raise AssertionError('loss accepted')
b=(Path(x['directory'])/'admission.bin.partial').read_bytes();tmp=Path('/tmp/me1-build/t3100/corrupt.partial');tmp.write_bytes(b[:300]+bytes([b[300]^1])+b[301:])
try:events(tmp)
except AssertionError:pass
else:raise AssertionError('corruption accepted')
(O/'test.json').write_text(json.dumps(dict(status='PASS',criterion=criterion,exact_cpp_cases=8,admission_rows=4,eligible=2,missing_scene_rejected=True,loss_rejected=True,corruption_rejected=True,fixture_sha256=x['capture_sha256']),indent=2));print('PASS exact T3065 C++ classifier; existing four-ticket fixture; clipped/dependency/missing scene/loss/corruption gates')
