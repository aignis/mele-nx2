from pathlib import Path
import hashlib,json
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3069';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
control=json.loads((R/'out/t3064/control-identity.json').read_text())['selected'];cur=json.loads((R/'out/t3064/identity.json').read_text())['selected'];ref=json.loads((R/'out/t3061/manifest.json').read_text())['inputs'];known=set(ref.values());same=[];missing=[]
for p,h in control.items():
 assert sha(p)==h,p
 if p not in cur:continue
 assert cur[p]==h,p
 (same if h in known else missing).append(dict(path=p,sha256=h))
assert len(same)==550 and len(missing)==1 and missing[0]['path'].endswith('/lift_overlay.o');assert len(control)==len(cur)==552
(O/'control-coverage.json').write_text(json.dumps(dict(status='PASS_551_CONSERVED_CONTROL_INPUTS',control_inputs=552,unchanged_control_inputs=len(same)+len(missing),exact_to_T3061_full_audited_inputs=same,reexamined_original_overlay=missing,archive_delta='One backend member against control; compared member-by-member with T3061 audited T3049 archive; changed legacy renderer members also audited before/after relocation.',fallback='Complete final T3064 ELF scan plus raw executable word sweep; no inherited final relocation assumed.'),indent=2));print('PASS 551 control inputs conserved: 550 exact to T3061; original HUD audited anew')
