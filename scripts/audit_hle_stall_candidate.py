"""Audit the actual diagnostic link against the sealed reviewed combined candidate (WSL)."""
import argparse, hashlib, json, re, subprocess
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--stage',type=Path,required=True);a=p.parse_args()
s=a.stage.resolve();root=Path(__file__).resolve().parents[1];ref=root.parent/'combined-game-nro-review-v3'
h=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((ref/'review-manifest.json').read_text())
for rel,d in m['artifacts'].items(): assert h(ref/rel.replace('\\','/'))==d,rel
build=json.loads((s/'build-manifest.json').read_text());assert build['stall_observer'] and build['quota']==1000 and build['spin_yield']==0
original=json.loads((ref/'object-origins.json').read_text());current=json.loads((s/'object-origins.json').read_text())
assert current['preserved_objects']==original['preserved_objects'] and len(current['preserved_objects'])==13
for name,d in original['preserved_objects'].items():assert h(s/'objects'/name)==d
assert h(s/'libgcn_unique.a')==h(ref/'libgcn_unique.a')
corpus={f.name:h(f) for f in (s/'corpus').glob('*.o')};assert len(corpus)==466
for name,d in corpus.items():assert d==h(ref/'corpus'/name),name
link=json.loads((s/'link-manifest.json').read_text());policy=json.loads((s/'policy.json').read_text())
assert link['status']=='PASS' and len(link['cpu_abi'])==468 and policy['cpu_abi'].startswith('ME1CPU2:')
assert link['before']==link['after']
for name,d in current['preserved_objects'].items():assert link['after']['files'][name]['sha256']==d
for name,d in corpus.items():assert link['after']['files'][str(s/'corpus'/name)]['sha256']==d
changes=[]
for f in (ref/'sources/runtime').rglob('*'):
 if f.is_file():
  rel=f.relative_to(ref/'sources');other=root/rel
  if other.exists() and f.read_bytes().replace(b'\r\n',b'\n')!=other.read_bytes().replace(b'\r\n',b'\n'):changes.append(str(rel))
assert set(changes)=={'runtime/switch/source/lift_nro_io.c','runtime/switch/source/runtime_lift.c','runtime/switch/source/lift_dispatch.c','runtime/switch/source/lift_threads.c'},changes
assert build['hle_observer']
# Exact reviewed HLE runtime, including new headers, not just an allowed delta list.
review=root.parent/'e1-hle-review-20261123'
evidence=json.loads((review/'evidence-manifest.json').read_text())
for rel,d in evidence.items():
 f=root.parent.parent/rel.replace('\\','/');assert f.stat().st_size==d['bytes'] and h(f)==d['sha256'],rel
approved=review/'sources'
for f in (approved/'runtime').rglob('*'):
 if f.is_file() and '/test/' not in str(f):
  rel=f.relative_to(approved);assert f.read_bytes().replace(b'\r\n',b'\n')==(s/'sources'/rel).read_bytes().replace(b'\r\n',b'\n'),str(rel)
stall=root.parent/'combined-stall-nro-review-v1'
sealed=json.loads((stall/'review-manifest.json').read_text())
for rel,d in sealed['artifacts'].items():assert h(stall/rel.replace('\\','/'))==d,rel
for f in (stall/'corpus').glob('*.o'):assert h(f)==h(s/'corpus'/f.name)
assert json.loads((stall/'object-origins.json').read_text())['preserved_objects']==current['preserved_objects']
assert h(root/'runtime/switch/Makefile.runtime-lift')==h(ref/'sources/runtime/switch/Makefile.runtime-lift')
for folder in ['me1']:
 for f in (ref/'delivery'/folder).iterdir():assert h(f)==h(s/'delivery'/folder/f.name),f.name
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump';proof=s/'observer-proof';proof.mkdir(exist_ok=False)
for symbol in ['main','lift_stall_observer_sample','__lift_stall_observer_sample_veneer']:
 data=subprocess.check_output([objdump,'-d','--disassemble='+symbol,str(s/'candidate.elf')]);(proof/(symbol+'.txt')).write_bytes(data)
 if symbol=='main':assert b'<__lift_stall_observer_sample_veneer>' in data
 elif symbol=='lift_stall_observer_sample':assert b'<lift_stall_observer_sample>:' in data
veneer=(proof/'__lift_stall_observer_sample_veneer.txt').read_text()
page=int(re.search(r'adrp\s+x16, ([0-9a-f]+)',veneer)[1],16)
low=int(re.search(r'add\s+x16, x16, #0x([0-9a-f]+)',veneer)[1],16)
assert re.search(r'br\s+x16',veneer)
target=int(re.search(r'^([0-9a-f]+) <lift_stall_observer_sample>:',(proof/'lift_stall_observer_sample.txt').read_text(),re.M)[1],16)
assert page+low==target,'observer veneer target mismatch'
for fmt in [b'HLE_STATE build=',b'STALL_SAMPLE build=',b'STALL_SLOT build=',b'STALL_END build=']:assert fmt in (s/'candidate.elf').read_bytes()
for symbol in ['host_shim_hit','lift_hle_observer_read','lift_hle_observer_enter','lift_hle_observer_leave','lift_hle_observer_reset','lift_hle_observer_retire']:
 data=subprocess.check_output([objdump,'-d','--disassemble='+symbol,str(s/'candidate.elf')]);(proof/(symbol+'.txt')).write_bytes(data)
 assert ('<'+symbol+'>:').encode() in data,symbol
sampler=(proof/'lift_stall_observer_sample.txt').read_text();assert '<lift_hle_observer_read>' in sampler
cc='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-gcc'
macros=subprocess.check_output([cc,'-D__SWITCH__','-I/opt/devkitpro/libounce/include','-I/opt/devkitpro/libnx/include','-dM','-E','-'],input=b'#include <switch.h>\n')
assert b'#define __SWITCH2__ 1' in macros;(proof/'platform-macros.txt').write_bytes(macros)
header=Path('/opt/devkitpro/libounce/include/switch/arm/counter.h');(proof/'counter.h').write_bytes(header.read_bytes())
assert b'cntpct_el0' in header.read_bytes() and b'cntfrq_el0' in header.read_bytes()
provenance=json.loads((s/'compile-provenance.json').read_text());assert str(header) in provenance['actual_make_dependencies']
oldprov=json.loads((ref/'compile-provenance.json').read_text());assert provenance['tools']==oldprov['tools'],'toolchain changed'
report={'status':'PASS','build_id':build['build_id'],'reference_manifest_sha256':h(ref/'review-manifest.json'),'reference_artifacts_unchanged':len(m['artifacts']),
 'hle_source_commit':'9ad92c78c162ee5caf4f3224e9e19bca68d8e4a2','stall_reference_artifacts_unchanged':len(sealed['artifacts']),'stall_reference_manifest_sha256':h(stall/'review-manifest.json'),'corpus_objects_byte_identical':len(corpus),'preserved_renderer_objects':13,'gcn_archive_identical':True,'cpu_abi_objects_actual_link':len(link['cpu_abi']),
 'load_files':len(link['after']['files']),'archive_members':len(link['after']['members']),'runtime_source_deltas':changes,'toolchain_identical':True,
 'observer_call_present_in_actual_main':True,'observer_veneer_target':hex(target),'switch2_header':{'path':str(header),'sha256':h(header),'macro':'__SWITCH2__=1','ticks':'CNTPCT_EL0; tick_hz from CNTFRQ_EL0'},
 'quota':1000,'spin_yield':0,'renderer_scope':'13 historical local replay objects, not upstream f952','resources':'identical to reviewed combined delivery',
 'limits':'CPU ticks on Horizon unvalidated; non-atomic snapshots; SD writes perturb; no PC/executing slot/OS worker state; HLE active may be suspended; no console execution or transfer'}
(s/'observer-audit.json').write_text(json.dumps(report,indent=2));print('STALL_CANDIDATE_AUDIT_PASS',len(corpus),len(m['artifacts']))
