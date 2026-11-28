"""Reuse the seven bridge cases and HLE positive/negative fixtures under system QEMU.
Build on ext4; stage only ELF for the installed Windows QEMU.
"""
import argparse,json,subprocess,tempfile,hashlib
from pathlib import Path
ap=argparse.ArgumentParser();ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=False)
root=Path(__file__).resolve().parents[4];bank=root/'tests/arm64/indirect'
qemu='/mnt/c/Program Files/qemu/qemu-system-aarch64.exe'
reports=[]
for name,fixture,main,bridge,negative in [
 ('bridge-reference','fixture.S','main.c',bank/'reference_bridge.S',False),
 ('bridge-negative','fixture.S','main.c',bank/'observed_bridge.S',True),
 ('hle-reference','shim_fixture.S','shim_check.c',bank/'reference_shim_bridge.S',False),
 ('hle-negative','shim_fixture.S','shim_check.c',bank/'observed_shim_bridge.S',True)]:
 obj=a.out/(name+'.o');elf=a.out/(name+'.elf')
 subprocess.run(['aarch64-linux-gnu-gcc','-ffreestanding','-fno-builtin','-mgeneral-regs-only','-O2','-c',str(bank/main),'-o',str(obj)],check=True)
 cmd=['aarch64-linux-gnu-gcc','-nostdlib','-static','-no-pie','-I'+str(root/'runtime/bare'),'-Wl,-T,'+str(bank/'link.ld'),str(bank/'start.S'),str(bank/fixture),str(bridge),str(obj)]
 subprocess.run(cmd+['-o',str(elf)],check=True,capture_output=True)
 with tempfile.TemporaryDirectory(prefix='t777-',dir='/mnt/c/Users/halco/AppData/Local/Temp') as stage:
  target=Path(stage)/'test.elf';target.write_bytes(elf.read_bytes())
  win='C:'+str(target)[6:].replace('/','\\')
  timed=False
  try:
   r=subprocess.run([qemu,'-M','virt','-cpu','max','-m','128','-nographic','-monitor','none','-nic','none','-semihosting-config','enable=on,target=native','-kernel',win],capture_output=True,timeout=3);text=(r.stdout+r.stderr).decode(errors='replace');rc=r.returncode
  except subprocess.TimeoutExpired as exc:
   text=((exc.stdout or b'')+(exc.stderr or b'')).decode(errors='replace');rc=None;timed=True
 (a.out/(name+'.log')).write_text(text)
 passed=(timed and 'BEGIN call 1' in text and 'T\n' in text and 'RESULT:' not in text) if name=='bridge-negative' else (rc==1 and 'FAIL direct RSP 1' in text and 'FAIL external RSP 1' in text) if negative else rc==0 and 'RESULT: PASS' in text
 reports.append(dict(case=name,passed=passed,rc=rc,timeout=timed,bridge_sha256=hashlib.sha256(bridge.read_bytes()).hexdigest()))
 print(name,passed,flush=True)
(a.out/'result.json').write_text(json.dumps(reports,indent=2)+'\n')
assert all(r['passed'] for r in reports)
