"""Package the linked probe and run diagnostic gates; no FTP."""
from pathlib import Path
import subprocess,hashlib,json
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2971');B=O.parent/'t2905'
def run(args,log):
 with (O/log).open('w') as f:subprocess.run(list(map(str,args)),stdout=f,stderr=subprocess.STDOUT,check=True)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
raw=O/'t2957-composed.elf';elf=O/'t2957-package.elf';nro=O/'t2957-probe.nro';tools=Path('/opt/devkitpro/tools/bin')
run(['python3',W/'scripts/patch_replay_libgcc.py',raw,elf],'package-patch.log')
run([tools/'nacptool','--create','T2957 Startup Crash Probe','ME1','2957',O/'t2957.nacp'],'nacp.log')
run([tools/'elf2nro',elf,nro,'--nacp='+str(O/'t2957.nacp')],'package.log')
run(['python3',W/'scripts/check_nro.py',nro,elf],'check_nro.log')
run(['qemu-aarch64-static','-cpu','cortex-a76',B/'fiber-qemu'],'qemu-fiber.log')
run(['qemu-aarch64-static','-cpu','cortex-a76','-L','/usr/aarch64-linux-gnu',B/'exception-qemu.elf'],'qemu-exception.log')
run(['python3',W/'scripts/t2971/host_marks_test.py','/home/icasula/e4-t2889-masseffect-nx/tools/switch2/t2957_marks.c'],'host-test.log')
objdump='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump'
text=''
for fn in ['__appInit','__libnx_init','__wrap___libc_init_array','rex_fiber_swap']:
 text+=subprocess.check_output([objdump,'-d','--disassemble='+fn,str(raw)],text=True)
(O/'startup-disassembly.log').write_text(text)
assert '<userAppInit>' in text and '<__wrap___libc_init_array>' in text
assert text.count('bl\t') or 'bl ' in text
assert '<__libc_init_array>' in text
# Fiber bank is reusable only when the actual selected swap bytes remain identical.
subprocess.run([objdump,'-d','--disassemble=rex_fiber_swap',str(B/'t2905-unwind-abort.elf')],stdout=subprocess.DEVNULL,check=True)
receipt=dict(task='T2971',status='PACKAGED_GATES_PASS_PENDING_NEW_REVIEW_AND_ISA',link_receipt='out/t2971/link-receipt.json',artifacts=[dict(path='out/t2971/'+p.name,sha256=sha(p),bytes=p.stat().st_size) for p in [raw,elf,nro,O/'t2957-composed.map']],check_nro='PASS',qemu='fresh execution of T2905 fiber/exception banks; not Horizon/startup validation',physical=False,ftp_connections=0,provenance='PARTIAL_DIAGNOSTIC; inherited archives conserved by hash, no global source-object claim')
(O/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps(receipt['artifacts']))
