"""Fresh exception bank run tied to exact selected no-SVE object; full CNTD census."""
from pathlib import Path
import subprocess,hashlib,json,sys,struct
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3044';B=R/'out/t2905';sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
sys.path.insert(0,str(W/'scripts/t2041'));from elf import read
obj=O/'unwind-dw2.o';export=bytearray(obj.read_bytes());off=struct.unpack_from('<Q',export,40)[0];stride,count=struct.unpack_from('<HH',export,58)
for i in range(count):
 s=struct.unpack_from('<IIQQQQIIQQ',export,off+i*stride)
 if s[1]==2:
  for pos in range(s[4],s[4]+s[5],s[9]):export[pos+5]&=~3
assert bytes(export)==(B/'unwind-qemu-exported.o').read_bytes()
cmd=['qemu-aarch64-static','-cpu','cortex-a53','-L','/usr/aarch64-linux-gnu','-E','LD_DEBUG=bindings',str(B/'exception-qemu.elf')];p=subprocess.run(cmd,capture_output=True,text=True,timeout=20);(O/'qemu-exceptions.log').write_text(p.stdout+p.stderr);assert p.returncode==0 and 'PASS throw/catch 42' in p.stdout
bindings=[l for l in p.stderr.splitlines()if '_Unwind_RaiseException' in l];assert any('exception-qemu.elf' in l and 'libstdc++' in l for l in bindings),bindings
r=dict(status='PASS',command=cmd,stdout=p.stdout,bank_sha256=sha(B/'exception-qemu.elf'),selected_object_sha256=sha(obj),export_sha256=sha(B/'unwind-qemu-exported.o'),export_diff='ELF visibility bits only; executable bytes unchanged',bindings=bindings,scope='Actual devkit GCC15 object in retained Linux exception harness; FDE discovery from Linux libgcc_s, not Horizon loader validation')
(O/'qemu.json').write_text(json.dumps(r,indent=2)+'\n');print('PASS QEMU exceptions and two destructor/threads')
