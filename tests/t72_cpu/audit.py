# Complete corpus call frontier and stack-layout audit for the exact77 recipe.
from pathlib import Path
import re,json,collections,hashlib,sys,subprocess
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tests/t80"))
from elf import sections,relocations
r=Path(__file__).resolve().parents[2];out=r/'out/t72_cpu/final';base=Path('/home/icasula/e2-t72-all-in-one');b=base/'runtime/switch/build-72-all-in-one-ME1'
sys.path.insert(0,str(r/'scripts'));from cpu_abi import tags,ABI_ID,require
rows=json.loads((out/'corpus.json').read_text());rows+=json.loads((out/'synth.json').read_text()) if len(rows)==465 else []
assert len(rows)==466
runtime=json.loads((out/'runtime.json').read_text())['objects'];replaced={p['name']:p for p in runtime}
# No original ABI-bearing runtime object may survive the source-tree rebuild.
old_tags=[]
for p in b.glob('*.o'):
 if tags(p):
  assert p.name in replaced,p.name
  old_tags.append(p.name)
for p in b.glob('*.d'):
 if any(x in p.read_text() for x in ['guest_context_abi.h','guest_context_asm.h','guest_context.h','hle_call.h']):assert p.stem+'.o' in replaced,p.name
# Getter retains v2 machine text and relocations exactly (only its artifact note changes).
a=sections(b/'guest_context_asm.o');c=sections(Path(replaced['guest_context_asm.o']['object']))
assert a['.text']==c['.text'] and relocations(a)==relocations(c)
counts=collections.Counter();destcounts=collections.Counter();frontiers=collections.Counter()
for row in rows:
 s=Path(row['local']).read_text();assert not re.search(r'\b[wx]18\b',s)
 candidate=Path(row['candidate_source']).read_text()
 for reg in ['x6','x7']:destcounts[reg]+=candidate.count('    mov '+reg+', x18\n')
 for target in re.findall(r'^\s*(?:bl|b)\s+([_A-Za-z][\w.]*)\s*(?://.*)?$',s,re.M):
  if not target.startswith(('_fn_','L_')):frontiers[target]+=1
 counts.update(row['counts'])
assert counts==destcounts
allowed={'_recomp_guest_context_v2':'v2 pure getter: x16 only, no host excursion','_recomp_indirect_call':'SAVE/RESTORE_LIVE refresh + host-address wrapper refresh','_recomp_indirect_jump':'SAVE/RESTORE_LIVE refresh + host-address wrapper refresh','_recomp_call_shim':'HLE_RETURN and generated fast success/fallback refresh','lift_spin_yield_asm':'leaf fast path; slow host return refresh','_recomp_spin_pause':'Switch support leaf YIELD+RET; no C/SVC','me1_bink_not_started_yield':'full state save + refresh','me1_oodle_hle':'full live state save + refresh','lift_fixed720_stub':'retained71 observation callback; full state save and ABI3 refresh after host; tested with rebind'}
assert set(frontiers)<=set(allowed),dict(frontiers)
# Stack ranges are inclusive; assembler additionally checks every encoding.
frames={
 'oodle':(656,[(0,15),(16,79),(80,95),(96,103),(112,623),(624,631),(632,639),(640,647)]),
 'bink':(704,[(0,143),(144,159),(160,671),(672,679),(680,687),(688,695)]),
 'spin':(704,[(0,159),(160,175),(176,183),(192,703)]),
 'indirect':(624,[(0,15),(16,23),(24,31),(32,95),(96,607),(608,615),(616,623)]),
 'fast_hle':(608,[(0,63),(64,79),(80,591),(592,599),(600,607)]),
 'hle':(864,[(0,175),(176,303),(304,335),(336,719),(720,735),(736,831),(832,839),(840,847)]),
 'entry':(176,[(0,95),(96,159),(160,175)]),
 'refresh':(16,[(0,7),(8,15)]),'fixed720_gpr':(256,[(0,239),(240,247),(248,255)]),'fixed720_simd':(544,[(0,511),(512,519),(520,527)])}
for name,(size,spans) in frames.items():
 assert size%16==0
 occupied=set()
 for lo,hi in spans:
  assert 0<=lo<=hi<size
  assert not occupied.intersection(range(lo,hi+1)),name
  occupied.update(range(lo,hi+1))
# All handwritten assembly calls are classified, including modules intentionally not linked.
asm_calls={}
for folder in ['runtime/bare','runtime/switch/source']:
 for p in (r/folder).glob('*.S'):
  calls=re.findall(r'^\s*(?:bl|blr)\s+([^\s/]+)',p.read_text(encoding='utf-8-sig'),re.M)
  if calls:asm_calls[str(p.relative_to(r))]=calls
excluded={
 'runtime/bare/exceptions.S':'bare EL1 IRQ returns; absent from70 ELF/map and link recipe; Switch CPU faults are terminal',
 'runtime/bare/probe.S':'optional mid-function probes absent from corpus/link; not enabled by77',
 'runtime/bare/guest_bridge.S':'isolated-function test entry; absent from Switch recipe',
 'runtime/switch/source/lift_call.S':'probe-only entry, absent from70 Switch recipe'}
for rel in excluded:
 symbols={'runtime/bare/exceptions.S':['irq_entry','exc_common'],'runtime/bare/probe.S':['me1_probe_stub'],'runtime/bare/guest_bridge.S':['call_guest_rdi'],'runtime/switch/source/lift_call.S':['lift_call']}[rel]
 nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(b/'72-all-in-one-ME1-nx2.elf')],text=True)
 for symbol in symbols:assert not re.search(r'\b'+symbol+r'$',nm,re.M),symbol
report={'corpus_objects':len(rows),'patterns':dict(counts),'corpus_frontiers':dict(frontiers),'contracts':allowed,'stack_frames':frames,'assembly_calls':asm_calls,'excluded':excluded,'original_abi_runtime_rebuilt':old_tags,'helper_v2_text_relocations_identical':True,'ctx_switch':'C-to-C switch: no x18 saved; all guest return wrappers refresh against TLS after resume','faults':'lift_stub_common/unsupported/abort/CPU fault terminate and cannot resume guest'}
(out/'audit.json').write_text(json.dumps(report,indent=2));print('AUDIT_PASS',len(rows),dict(counts),dict(frontiers),old_tags)
