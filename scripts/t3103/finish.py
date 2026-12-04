from pathlib import Path
import subprocess,json,hashlib,re
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3103';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text());obj='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump';elf=O/'switch-nx2.elf'
for name in ['lift_profile_sample','lift_overlay_poll','lift_vc_present_mark','lift_vc_present_close','lift_vc_present_boundary']:
 d=subprocess.check_output([obj,'-d','--disassemble='+name,str(elf)],text=True);(O/(name+'.dis')).write_text(d)
sampler=(O/'lift_profile_sample.dis').read_text();assert len(re.findall(r'\bbl\s+.*<lift_vc_present_boundary>',sampler))>=2;assert '<lift_vc_present_close>' in sampler
# Resolve overlay entry from symbol listing rather than assuming static function names.
all_dis=subprocess.check_output([obj,'-d','--disassemble=runtime_input',str(elf)],text=True)
if '<lift_vc_present_mark>' not in all_dis:
 all_dis=subprocess.check_output([obj,'-d',str(R/'out/t3103-build/lift_overlay.o')],text=True) if False else subprocess.check_output([obj,'-dr',str(R/'out/t3103-build/lift_overlay.o')],text=True)
assert 'lift_vc_present_mark' in all_dis and 'lift_profile_mark' in all_dis;(O/'marker-path.dis').write_text(all_dis)
base=read(R/'out/t3090/identity.json');identity=read(O/'identity.json');delta=read(O/'delta.json');expected={delta['changes'].get(p,p):sha(delta['changes'][p]) if p in delta['changes'] else h for p,h in base['selected'].items()};assert identity['selected']==expected
q=read(O/'qemu/receipt.json');assert q['status']=='PASS';rec=read(R/'out/t3103-build/objects.json');C=rec['source_commit'];g=['git','--git-dir='+str(R/'.git')]
for p in ['renderer/base133/layers/01/t3059_present.h','runtime/switch/source/lift_session.c','scripts/t3103/fixture.cpp']:
 assert (W/p).read_bytes().replace(b'\r\n',b'\n')==subprocess.check_output(g+['show',C+':'+p])
receipt=dict(task='T3103+T3105',status='LOCAL_LINK_CHECK_NRO_QEMU_PASS_REVIEW_ISA_PENDING',producer_commit=C,composition_commit=identity['commit'],coverage='PARTIAL_DIAGNOSTIC; inherited source-to-object conserved by hash only',conserved_inputs=len(expected)-len(delta['changes']),qemu=q,producer_receipt_sha256=sha(R/'out/t3103-build/objects.json'),artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in [elf,O/'switch.map',O/'T3103-mark-capture.nro']},configuration='GFX_DIAG default OFF; capture armed at persisted Marcar tramo; first SAMPLER >95s requests close, drains active presents; independent 1MiB marked SAMPLER reserve',limits='Local synthetic QEMU with real header/session; not physical GPU/Horizon. 40000 postmark records; overflow remains explicit invalidation. Review and incremental ISA pending.',recipe='python3 scripts/t3103/build.py PRODUCER_COMMIT; python3 scripts/t3103/compose.py; python3 scripts/t3103/finish.py',reader='python scripts/t3099/analyze.py SPECS.json RESULT.json')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))
