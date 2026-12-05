"""Record T3462 manual image inspection and verify immutable bank/NRO evidence."""
import json,hashlib,subprocess
from pathlib import Path
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3462'
def local(p):return Path(p.replace('/mnt/v/','V:/'))
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def bound(p):return dict(path=str(p),sha256=sha(p))
x=json.loads((O/'visual-binding.json').read_text());assert sha(local(x['nro']))==x['nro_sha256'];assert sha(R/'out/t3457/link-selection.json')==x['selection_sha256']
assert len({i['path'] for i in x['images']})==len(x['images'])==44
for i in x['images']:assert sha(local(i['path']))==i['sha256']
tests=json.loads((O/'producer/tests.json').read_text());cases=[]
for case in tests['cases']:
 p=local(case['log']).parent;life=json.loads((p/'lifecycle.json').read_text());assert life['auto_exit'] and life['closed'] and life['result_presented'] and life['finalized']==1
 log=p.parents[2]/'qemu.log';text=log.read_text();assert 'menu=0 mode=0' in text and 'DRAW transition menu=0 mode=0' in text
 cases.append(dict(case=case['case'],lifecycle=bound(p/'lifecycle.json'),hud=bound(p/'hud-progress.log'),rasterizer_log=bound(log)))
inspected=[]
for i in x['images']:
 name=Path(i['path']).name
 if ('complete-' in name and any(tag in name for tag in ['00-phase','01-transition','02-phase','07-phase'])) or ('missing-C3-' in name and '07-phase' in name) or (any(c in name for c in ['invalid-config-','unconsumed-timeout-','no-admission-timeout-']) and '03-phase' in name):inspected.append(i)
result=dict(task='T3462',status='PASS_VISUAL_BANK_ONLY',commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip(),nro_sha256=x['nro_sha256'],selection_sha256=x['selection_sha256'],images=len(x['images']),manually_inspected=inspected,findings='1280x720 images: closed menu, readable OFF 99/100 s, transition, joint, saved-validity-pending and explicit failure reasons; no clipping of essential status. Selected rasterizer appends unavailable measurement lines. No renderer changes.',cases=cases,artifacts=[bound(O/p) for p in ['visual-binding.json','selected-visual-sources.json','bank-sources.tar.gz','producer/binary.json','producer/producer.arm64.elf','producer/tests.json','producer/sources.json']],limits=x['limits'],physical_pass=False)
(O/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print('PASS visual bank: 44 new image hashes, 8 cases, final NRO/selection unchanged; no physical evidence')
