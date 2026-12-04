from pathlib import Path
import subprocess,json,hashlib,re
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3090';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();read=lambda p:json.loads(Path(p).read_text());elf=O/'switch-nx2.elf';obj='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
dis=subprocess.check_output([obj,'-d','--disassemble=lift_profile_sample',str(elf)],text=True);(O/'sampler.dis').write_text(dis)
lines=dis.splitlines();calls=[i for i,l in enumerate(lines) if re.search(r'\bbl\s+.*<lift_vc_present_boundary>',l)];assert len(calls)==3,calls
middle=lines[calls[0]+1:calls[1]];assert any(re.search(r'\bblr\s+x',l) for l in middle)
# Preserve complete boundary implementation for independent review.
boundary=subprocess.check_output([obj,'-d','--disassemble=lift_vc_present_boundary',str(elf)],text=True);(O/'boundary.dis').write_text(boundary);assert 'pthread_mutex' in boundary
assert b'present_bridge_valid=%d present_before=%llu present_after=%llu' in elf.read_bytes()
bank=R/'out/t3089-bank/receipt.json';q=read(bank);h=read(R/'out/t3089-build/handoff.json');assert q['commit']==h['source_commit'];assert sha(R/'out/t3089-bank/fixture.elf')==q['binary_sha256']
for p in ['renderer/base133/layers/01/t3059_present.h','runtime/switch/source/lift_session.c']:
 assert hashlib.sha256(subprocess.check_output(['git','--git-dir='+str(R/'.git'),'show',h['source_commit']+':'+p])).hexdigest()==q['inputs'][p]
identity=read(O/'identity.json');delta=read(O/'delta.json');base=read(R/'out/t3064/identity.json');changes=delta['changes'];expected={changes.get(p,p):sha(changes[p]) if p in changes else v for p,v in base['selected'].items()};assert identity['selected']==expected
receipt=dict(task='T3090',status='LOCAL_LINK_CHECK_NRO_QEMU_EVIDENCE_PASS_REVIEW_ISA_PENDING',commit=identity['commit'],producer_commit=h['source_commit'],source_scope='Integration keeps manual-capture hooks; linked backend is exact T3064 variant from T3089 with alignment only. Producer receipts checked against producer commit, not integration variant.',coverage='PARTIAL_DIAGNOSTIC; inherited source-to-object not accredited',qemu=dict(receipt=str(bank),sha256=sha(bank),scope=q['scope'],reused=True),elf_order=dict(before_call=lines[calls[0]].strip(),after_call=lines[calls[1]].strip(),indirect_profile_source_between=True,null_profile_source_after_call=lines[calls[2]].strip(),disassembly_sha256=sha(O/'sampler.dis')),conserved_inputs=delta['conserved_inputs'],artifacts={p.name:dict(sha256=sha(p),bytes=p.stat().st_size) for p in [elf,O/'switch.elf',O/'switch.map',O/'T3090-present-alignment.nro']},recipe='python3 scripts/t3090/compose.py && python3 scripts/t3090/finish.py',review='Pending independent final ELF review; no review claimed',isa='Pending incremental audit',configuration='GFX_DIAG default OFF inherited from T3064; local preparation only')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt,indent=2))

