"""Bind autonomous behavior evidence to exact retained control objects and linked symbols."""
import json,hashlib,subprocess
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3540';TC='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-'
def load(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
b=load(R/'out/t3264/link-selection.json');c=load(O/'link-selection.json');e=load(R/'out/t3488/receipt.json')
retained=c['retained_autonomous_objects'];assert len(retained)==8
for p,h in retained.items():assert b['selected']['switch'][p]==h==c['selected']['switch'][p]==sha(p)
old=b['selected']['switch'];new=c['selected']['switch'];removed=set(old)-set(new);added=set(new)-set(old)
assert removed=={b['archive']['archive']};assert added=={c['archive']['archive']};assert all(new[p]==old[p] for p in set(old)&set(new))
syms=subprocess.check_output([TC+'nm','-C',O/'switch.elf'],text=True);(O/'autonomous-required-symbols.txt').write_text('\n'.join(l for l in syms.splitlines() if any(n in l for n in ['lift_bench_','lift_off_bench_','lift_capture_exit_','lift_capture_io_'])))
required=[line.split()[-1] for line in e['linked_symbols']['t3264']['matching_defined_symbols']]
for name in required:assert name in syms,name
out=dict(task='T3540',status='PASS_CONTROL_OBJECT_IDENTITY_AND_LINKED_ROUTES',nro_sha256=sha(O/'T3540-F1-EXPERIMENTAL-ME1.nro'),selection_sha256=sha(O/'link-selection.json'),retained=retained,changed_selected_inputs=dict(removed=sorted(removed),added=sorted(added)),control_sources=e['control_sources'],control_call_sites=e['control_call_sites'],physical_control=e['physical_control'],prior_analysis=dict(path='out/t3488/receipt.json',sha256=sha(R/'out/t3488/receipt.json')),behavior=dict(duration='100 s inherited lift_off_bench/lift_autobench',progress='inherited overlay/runtime and backend Presented callback',persistence='inherited session and off bench',exit='inherited capture_exit and runtime'),limits=['Inherited by exact object identity and linked symbols; no physical validation of this candidate','ASC producer risk accepted under #882/P52; no synchronization PASS','Partial inherited source provenance remains; no global functional or graphics PASS'])
(O/'autonomous-evidence.json').write_text(json.dumps(out,indent=2));print('PASS eight autonomous objects, only renderer archive substituted')
