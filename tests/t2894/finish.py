"""Publish measured flags coverage and checkpoint evidence, without rerunning banks."""
from pathlib import Path
import hashlib,json,struct,re,datetime
W=Path(__file__).resolve().parents[2];O=Path('V:/masseffect/me1-sw2/out/t2894');M=W/'metadata/tasks/T2894';M.mkdir(parents=True,exist_ok=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
r=json.loads((O/'receipt.json').read_text());assert r['result']=='PASS_DIRECTED_FLAGS_AND_1024_PAIRED_CASES'
for name,artifact in r['artifacts'].items():assert sha(O/name)==artifact['sha256'],name
arith=['cf','pf','af','zf','sf','of'];szp=['pf','zf','sf'];all_flags=arith+['df']
contracts={
 'ADD/SUB/CMP':dict(defined=arith,preserved=['df'],undefined=[]),
 'INC/DEC':dict(defined=['pf','af','zf','sf','of'],preserved=['cf','df'],undefined=[]),
 'TEST/AND/OR/XOR':dict(defined=['cf','pf','zf','sf','of'],preserved=['df'],undefined=['af']),
 'SHL/SHR/SAR count_effective=0':dict(defined=[],preserved=all_flags,undefined=[]),
 'SHL/SHR/SAR count_effective=1':dict(defined=['cf','pf','zf','sf','of'],preserved=['df'],undefined=['af']),
 'SHL/SHR 1<count_effective<width':dict(defined=['cf','pf','zf','sf'],preserved=['df'],undefined=['af','of']),
 'SHL/SHR count_effective>=width':dict(defined=szp,preserved=['df'],undefined=['af','of','cf']),
 'SAR count_effective>1':dict(defined=['cf','pf','zf','sf'],preserved=['df'],undefined=['af','of']),
 'MOV/MOVSXD/LEA/PUSH/POP/CALL/RET/Jcc/JMP/NOP/PREFETCH':dict(defined=[],preserved=all_flags,undefined=[]),
}
pcs=[]
ref=(O/'reference.S').read_text()
for pc,inst in re.findall(r'// (0x[0-9a-f]+): (.*)',ref):
 op=inst.split()[0];kind='ADD/SUB/CMP' if op in ['ADD','SUB','CMP'] else 'INC/DEC' if op in ['INC','DEC'] else 'TEST/AND/OR/XOR' if op in ['TEST','AND','OR','XOR'] else 'MOV/MOVSXD/LEA/PUSH/POP/CALL/RET/Jcc/JMP/NOP/PREFETCH'
 assert op in ['ADD','SUB','CMP','INC','DEC','TEST','AND','OR','XOR','MOV','MOVSXD','LEA','PUSH','POP','CALL','RET','JE','JNE','JL','JGE','JMP','NOP','PREFETCHT0','DATA16'],op
 pcs.append(dict(pc=pc,instruction=inst,contract=kind))
(M/'flags-contract.json').write_text(json.dumps(dict(contracts=contracts,raw_shift_count='raw CL/imm8 & (width==64 ? 63 : 31)',undefined_implementation_choice='Retain previous storage, but never treat it as defined or guaranteed preserved',call_note='CALL/RET instruction preserves flags; callee effects are accounted separately',instructions=pcs,limitations=['ADC/SBB and rotations/double shifts are not validated by this directed bank','SIMD/x87/TSO/threading remain outside this task']),indent=2)+'\n')
coverage={n:dict(up=0,down=0,cases=0,zero_cases=0,zero_input_states=set(),raw_zero_counts=set()) for n in [8,16,32,64]}
for op,bits,a,b,initial,result,flags,defined,preserved in struct.iter_unpack('<9Q',(O/'oracle.bin').read_bytes()):
 c=coverage[bits];c['cases']+=1;c['up']|=(~initial&flags)&defined;c['down']|=(initial&~flags)&defined
 if op>=5 and not (b & (63 if bits==64 else 31)):
  assert (flags^initial)&0xcd5==0;c['zero_cases']+=1;c['zero_input_states'].add(initial);c['raw_zero_counts'].add(b)
for width,c in coverage.items():
 assert c['up']==c['down']==0x8d5;assert len(c['zero_input_states'])==128
 c['zero_input_states']=len(c['zero_input_states']);c['raw_zero_counts']=sorted(c['raw_zero_counts'])
(M/'transition-coverage.json').write_text(json.dumps(coverage,indent=2)+'\n')
(O/'transition-coverage.json').write_bytes((M/'transition-coverage.json').read_bytes())
checkpoints=[]
for run in r['paired_runs']:
 rows=[json.loads(s) for s in Path(run['trace']).read_text().splitlines()];assert rows[-1]==dict(result='EQUIVALENT',cases=1024)
 count={p:sum(row.get('point')==p for row in rows) for p in ['child_return','parent_return']};assert all(n==1024 for n in count.values());checkpoints.append(count)
prior=Path('V:/masseffect/me1-sw2/out/t2887');origins=json.loads((prior/'swarc-origin.json').read_text())
report=dict(task='T2894',status='PASS_DIRECTED_FLAGS_AND_PAIRED_TREE',compiled_source_commit=r['source_commit'],unit=r['flag_bank'],paired_runs=r['paired_runs'],checkpoint_counts=checkpoints,unchanged_instruction_dispatch_sha256=sha(O/'tree.cpp'),native_object_audit=json.loads((O/'native-object-audit.json').read_text()),corrected='PF for all 20 scalar helpers; AF for ADD/SUB/INC/DEC widths 8/16/32/64; TEST/logic AF stays undefined; masked-zero scalar shifts preserve all flags',integration=dict(helper='tests/t2894/flags.h',context_install='tests/t2894/install.py:patch_context',shift_install='tests/t2894/install.py:patch_shifts',example_pipeline='tests/t2894/prepare.py',dispatch='out/t2894/tree.cpp is byte-identical to T2873 tree.cpp; instruction-step reference preserved',scope='Installer corrects staging outputs; original T2873 artifacts remain unchanged'),attribution=dict(project='JTM-rootstorm/SwARc',author='JT',commit='9170ecc1',license='MIT',semantics=['Parity/SetSZP low-byte even parity','Add/Sub auxiliary carry bit4(a^b^r)','Raw count mask 31/63 and early return when effective count is zero'],known_origins=origins,header='tests/t2894/flags.h',historical='PS4Recomp D preserved 3aaddf5876ceebf51df19b8449948d7ec2847fca; GPL-2.0-or-later'),limits=['1024 parent/child fixtures, not full game/corpus parity','Scalar flags directed oracle includes six arithmetic flag transitions each width and DF preservation; no SIMD/x87 execution','Guest memory comparison covers full 40 MiB arena at checkpoints, including stack; net writes rather than transient store-event trace','Test callback only; imports/fibers remain unresolved','Mixed diagnostic ELF intentionally contains accepted ARM reference plus C++ candidate; not an integration ELF or NRO'],artifacts={n:a for n,a in r['artifacts'].items() if n in ['paired.elf','paired.map','flags.elf','oracle.elf','oracle.bin','qemu-paired-0.stdout','qemu-paired-1.stdout','shift-step.cpp','recomp_context.h','flags.h']})
(M/'evaluation.json').write_text(json.dumps(report,indent=2)+'\n');(M/'receipt.json').write_bytes((O/'receipt.json').read_bytes())
print(json.dumps(dict(unit=r['flag_bank'],checkpoints=checkpoints,artifacts=report['artifacts']),indent=2))
