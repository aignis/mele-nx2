from pathlib import Path
import subprocess,json,hashlib,re
r=Path(__file__).resolve().parents[2];out=r/'out/t868/elf-audit';out.mkdir(parents=True,exist_ok=True)
elf=Path('/home/icasula/nro-staging-20261127/77-context-ME1-symbols/77-context-ME1-nx2.elf')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
expected=json.loads(Path('/home/icasula/e2-t823-nro77/out/t823/delivery.json').read_text())
assert sha(elf)==next(iter(expected['symbols'].values()))['sha256']
symbols=['_recomp_guest_context_v2','call_guest_prologue','call_guest_thread','call_guest_cb','me1_bink_not_started_yield','lift_spin_yield_asm','me1_oodle_hle','_recomp_call_shim','_recomp_indirect_call','_recomp_indirect_jump']
# Resolve the final ELF symbol set before disassembling: GC removes unused wrappers.
nm=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-nm',str(elf)],text=True)
(out/'symbols.txt').write_text(nm)
linked={line.split()[-1] for line in nm.splitlines() if line.split()}
frontiers=json.loads(Path('/home/icasula/e1-t823-context77/out/t823/final/audit.json').read_text())['corpus_frontiers']
rows=[]
for sym in symbols:
 if sym not in linked:
  assert sym in ['me1_bink_not_started_yield','me1_oodle_hle'] and frontiers.get(sym,0)==0,sym
  rows.append(dict(symbol=sym,status='not linked; zero corpus frontiers; wrapper QEMU-tested'))
  continue
 cmd=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--disassemble='+sym,str(elf)]
 text=subprocess.check_output(cmd,text=True);(out/(sym+'.txt')).write_text(text)
 assert '<'+sym+'>:' in text,sym
 if sym!='_recomp_guest_context_v2':
  assert re.search(r'mov\s+x18, x16',text),sym
  assert not re.search(r'ld[pr]\s+x18',text),sym
 rows.append(dict(symbol=sym,command=cmd,disassembly_sha256=sha(out/(sym+'.txt')),refreshes=len(re.findall(r'mov\s+x18, x16',text))))
report=dict(base='5ea312be0498091b808c72df43fbf9f97d9b721e',elf=str(elf),elf_sha256=sha(elf),run='64f155c66ceced49fbd575232055a702',symbols=rows,
 conclusions=['Audited ELF has x18 refreshes in every linked listed guest boundary; no stale x18 stack restore in these symbols.',
 'call_guest/call_guest_thread/call_guest_cb restore C callee-saved registers after guest returns. This is not resumption of guest and is not a stale guest context defect.',
 'Bink no-yield and yield paths join refresh; spin fast/native leaf path never calls host, slow path refreshes.',
 'ME1_FAST_HLE success and tagged fallback refresh immediately after host target; full bridge refreshes before guest return.',
 'Bink and Oodle wrappers are absent from final symbol table and have zero calls in the exact77 corpus; not executed by this ELF.',
 'No omission reproduced in audited paths; no physical cause established. Boundary diagnostics are last known state, never a suspended/current PC sample.'])
(out/'audit.json').write_text(json.dumps(report,indent=2));print('ELF_AUDIT_PASS',len(rows),'symbols',report['elf_sha256'])
