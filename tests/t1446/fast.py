from pathlib import Path
import subprocess
R=Path(__file__).resolve().parents[2];T=Path(__file__).resolve().parent;O=R/'out/t1446/tests/fast';O.mkdir(parents=True,exist_ok=True)
cmd=['aarch64-linux-gnu-gcc','-g','-O2','-pthread','-I'+str(R/'runtime/bare'),'-I'+str(R/'runtime/switch/source'),str(T/'fast_abi.c'),str(T/'fast_abi.S'),str(R/'runtime/switch/source/sw_trampoline.S'),str(R/'runtime/switch/source/lift_terminal_record.c'),'-o',str(O/'fast')]
p=subprocess.run(cmd,capture_output=True,text=True);(O/'build.log').write_text(p.stdout+p.stderr);assert not p.returncode,p.stderr
log=O/'terminal.log'
if log.exists():log.unlink()
p=subprocess.run(['qemu-aarch64-static','-cpu','cortex-a72','-L','/usr/aarch64-linux-gnu',str(O/'fast'),str(log)],capture_output=True,text=True,timeout=30);(O/'run.log').write_text(p.stdout+p.stderr);assert not p.returncode,p.stdout+p.stderr
text=log.read_text();assert 'fast_abi_complete' in text;row=next(x for x in text.splitlines() if 'event=abi_first_fast ' in x);assert 'site=0x0000000000001000' in row and 'result=0x0000000000000020' in row and 'returned=1' in row;print('QEMU fast/slow/fallback flags, guest GPR, guest SP PASS')
