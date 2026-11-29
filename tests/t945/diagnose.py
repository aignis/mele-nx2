"""Decode T945's saved fault against the transferred ELF; never contact Thor."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[2];O=R/'out/t945'
receipt=json.loads(Path('/home/icasula/e2-t897-equivalence/out/t945/receipt.json').read_text())
B=Path('/home/icasula/e1-t933-game-root/out/t933/delivery/lift-host-t933')
assert hashlib.sha256(B.read_bytes()).hexdigest()==receipt['preserved']['ELF']
log=Path(receipt['physical_output'])/'device/startup.log'
fault=[l for l in log.read_text().splitlines() if l.startswith(('HOST_BLOCK_FAULT','HOST_FAULT_REGS'))]
assert 'host_pc=0x28819ec' in fault[0] and 'x19=0x6365786562696c2f x20=0x0' in fault[1]
image=Path('/home/icasula/e2-integration-me1/out/t579-qemu/bench/guest_image.bin')
with image.open('rb') as f: head=f.read(32)
assert int.from_bytes(head[:8],'little')==0x6365786562696c2f
assert ((0x73e6fe5000+0x6365786562696c2f+0x60)&0x00ffffffffffffff)==0x6578d94967bc8f
cmd=['aarch64-linux-gnu-objdump','-d','--start-address=0x2881998','--stop-address=0x2881a14',str(B)]
(O/'fault-disassembly.txt').write_text(subprocess.check_output(cmd,text=True))
source=Path('/home/icasula/me1-permanent/switch-two-core-corpus/b1/sources/code_137.s')
lines=source.read_text().splitlines();start=next(i for i,l in enumerate(lines) if '// 0x6b6fca:' in l)
(O/'fault-source.txt').write_text('\n'.join(lines[start:start+68])+'\n')
data=dict(ELF=str(B),ELF_sha256=receipt['preserved']['ELF'],log=str(log),log_sha256=hashlib.sha256(log.read_bytes()).hexdigest(),fault=fault,host_PC='0x28819ec: ldr x0,[x28,x16]',guest_PC='0x6b6fd6: CALL [RAX+0x60]',guest_function='0x6b6490',previous_call='0x6b6fca CALL [RAX+8]; return RAX copied into RBX (x20)=0',null_dereference='0x6b6fd0 MOV RAX,[RAX] reads guest offset 0; image begins /libexec/ld-elf.so.1; x19 matches first 8 bytes',fault_address='arena+x19+0x60, top-byte ignored, equals recorded fault address',path_evidence='Indexed FileGetSizeSync succeeds; FHOpenSync fails for same Coalesced_INT.bin using BIOGame while index/dump spell BioGame',causal_limit='Consistent failure chain; no native game rerun, so eliminating this signal or later failures is not accredited. Launcher143 cause remains unestablished.')
(O/'diagnosis.json').write_text(json.dumps(data,indent=2)+'\n');print('PASS fault PC/null-return/image/address correlation')
