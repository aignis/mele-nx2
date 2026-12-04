"""Execute exact Horizon ELF entry in bounded Linux QEMU; record the first platform boundary."""
from pathlib import Path
import subprocess,hashlib,json,resource
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3042';O.mkdir(exist_ok=True);T=Path('/tmp/me1-build/t3042');T.mkdir(parents=True,exist_ok=True);sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
elf=R/'out/t3021/masseffect-nx2.elf';nro=R/'out/t3021/masseffect-nx2.nro';assert sha(nro)=='ef4795e938edb6a43bccadd17e4ecec69f6233ad7c7d6add9324abf2fe3e0000'
cmd=['qemu-aarch64-static','-cpu','max','-singlestep','-d','in_asm','-D',str(O/'entry.trace'),'-strace',str(elf)]
def limits():resource.setrlimit(resource.RLIMIT_CORE,(0,0));resource.setrlimit(resource.RLIMIT_FSIZE,(8*1024*1024,8*1024*1024))
try:
 p=subprocess.run(cmd,cwd=T,stdin=subprocess.DEVNULL,capture_output=True,timeout=2,preexec_fn=limits);rc=p.returncode;stdout=p.stdout;stderr=p.stderr
except subprocess.TimeoutExpired as e:rc='TIMEOUT_2S';stdout=e.stdout or b'';stderr=e.stderr or b''
(O/'stdout.log').write_bytes(stdout);(O/'stderr.log').write_bytes(stderr)
objdump=['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objdump','-d','--start-address=0','--stop-address=512',str(elf)];dis=subprocess.check_output(objdump);(O/'entry-static.dis').write_bytes(dis)
r=dict(task='T3042',NRO_sha256=sha(nro),ELF_sha256=sha(elf),command=cmd,returncode=rc,stdout=stdout.decode(errors='replace'),stderr=stderr.decode(errors='replace'),trace_sha256=sha(O/'entry.trace'),limits='Exact candidate ELF entry under Linux user-mode QEMU; no hbloader ABI, Horizon SVC, relocator or GPU emulation. Not a game boot PASS.')
(O/'entry.json').write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2));print((O/'entry.trace').read_text()[-4000:])
