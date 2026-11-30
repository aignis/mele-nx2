import struct,subprocess,json,hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ELF=Path('/mnt/v/masseffect/me1-sw2/out/121-memory-recovery-prepared/121-memory-recovery-ME1-nx2.elf')
data=ELF.read_bytes();assert hashlib.sha256(data).hexdigest()=='43f7135e6882e88789ad0e18ac4abb50afe09e8faeffbbab4286a35d030caba9'
off=struct.unpack_from('<Q',data,32)[0];size,count=struct.unpack_from('<HH',data,54)
for i in range(count):
 typ,flags,fo,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',data,off+i*size)
 if typ==1 and va<=0xacaa940<va+fs:
  code=data[fo+0xacaa940-va:fo+0xacaaf54-va];break
assert code==(HERE/'code.bin').read_bytes()
cmd=json.loads((HERE/'build-command.json').read_text());cmd[cmd.index('-o')+1]=str(HERE/'probe');cmd[cmd.index('-o')-1]=str(HERE/'probe.c')
subprocess.run(cmd,check=True)
SYS='/home/icasula/e1-t590-native-inputs/out/t285/sysroot'
for mode,pc in [(0,None),(1,'0xacaaf30'),(2,'0xacaaf24')]:
 q=subprocess.run(['qemu-aarch64-static','-cpu','cortex-a72','-L',SYS,str(HERE/'probe'),str(HERE/'code.bin'),str(mode)],capture_output=True,text=True,timeout=30)
 assert q.returncode==(0 if mode==0 else 42),(mode,q.returncode,q.stderr)
 assert pc is None or pc in q.stdout
 print(mode,q.stdout.strip())
