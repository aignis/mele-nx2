"""Verify final T3497 binding without running the visual bank."""
from pathlib import Path
import hashlib,json
R=Path('V:/masseffect/me1-sw2');O=R/'out/t3501';O.mkdir(exist_ok=True);sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=R/'out/t3497/receipt.json';x=json.loads(p.read_text());n=x['binding']['nro'];assert n['sha256']==sha(n['path'])=='af2f789623005a4951752c05cb66d82a583bc5f001ee8337f4413cff2e65caee';s=x['binding']['selection'];assert sha(s['path'])==s['sha256'];assert len(x['checks'])==6 and all(c['match'] for c in x['checks']);assert len(x['images'])==21
for i in x['images']:assert sha(i['path'])==i['sha256']==sha(i['bank_original'])
for c in x['checks']:
 for key in ['object','receipt']:assert sha(c[key]['path'])==c[key]['sha256']
x.update(task='T3501',status='PASS_LEGIBILITY_BANK_BOUND_TO_FINAL_CANDIDATE_ONLY',binding_receipt=dict(path=str(p),sha256=sha(p)),matched_visual_source_count=6,visual_source_differences=[],execution_differences=['Bank uses ARM64 Linux QEMU with controlled time, profile, SDK, scene and presentation callback','Final Blackbox backend contains T3367 guards; backend and swapchain execution are not exercised by these images'],bank_repeated=False,nro_executed=False)
(O/'receipt.json').write_text(json.dumps(x,indent=2)+'\n');print('PASS final SHA, selection, 6 source matches, 21 unchanged bank images; no NRO execution')
