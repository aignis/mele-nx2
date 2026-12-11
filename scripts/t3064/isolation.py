from pathlib import Path
import subprocess,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3064';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
base=json.loads((R/'out/t2643/identity.json').read_text());known=base['selected']['switch'];paths={l[5:].strip() for l in (R/'out/t2643/switch.map').read_text().splitlines() if l.startswith('LOAD ') and l[5:].strip()!='linker stubs'};selected={p:sha(p) for p in paths}
for p,h in known.items():assert selected[p]==h,p
(O/'control-identity.json').write_text(json.dumps(dict(task='T3064',source='out/t2643/identity.json plus exact map LOAD census',selected=selected,elf_sha256=sha(R/'out/t2643/switch-nx2.elf'),nro_sha256=sha(R/'out/t2643/F4-V1-T2592-ME1.nro'),scope='Inherited accepted inputs conserved by hash, not newly accredited source-object'),indent=2))
cur=json.loads((O/'identity.json').read_text());expected=paths.copy();old=next(p for p in paths if p.endswith('/libvideocore-f2.a'));expected.remove(old);expected.add(str(O/'libvideocore-t3064.a'));assert set(cur['selected'])==expected
for p,h in cur['selected'].items():
 assert sha(p)==h
 if p!=str(O/'libvideocore-t3064.a'):assert selected[p]==h,p
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(O/'switch-nx2.elf')],text=True)
assert not any(' T '+x in nm for x in ['lift_r0v3_enabled','lift_r0v3_arm','lift_r0v3_stop','r0p_begin','r0s_start'])
assert any(l.endswith(' g_diag_on') and ' b ' in l for l in nm.splitlines())
(O/'isolation.json').write_text(json.dumps(dict(status='PASS_ONLY_BACKEND_MEMBER_CHANGED',baseline_LOAD_count=len(paths),candidate_LOAD_count=len(expected),unchanged_LOAD_files=len(paths)-1,GFX_DIAG='g_diag_on remains local BSS zero',CP_collectors_defined=False),indent=2));print('PASS isolated backend archive replacement;',len(paths)-1,'other LOAD files unchanged; GFX_DIAG zero; no CP collector')
