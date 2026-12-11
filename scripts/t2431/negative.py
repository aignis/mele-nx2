"""Negative check: corrupted TLS immediate must not receive a resolution PASS."""
from pathlib import Path
import struct,subprocess,json,sys
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2431-dispatch');T=Path('/tmp/me1-build/t2431')
T.mkdir(parents=True,exist_ok=True)
b=bytearray((O/'harness.elf').read_bytes());off=struct.unpack_from('<Q',b,32)[0];ent,n=struct.unpack_from('<HH',b,54)
for i in range(n):
 typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',b,off+i*ent)
 if typ==1 and va<=0x20<va+fs:
  where=pos+0x20-va;struct.pack_into('<I',b,where,struct.unpack_from('<I',b,where)[0]^(1<<10));break
else:raise AssertionError('missing lookup load')
(T/'corrupt.elf').write_bytes(b)
r=subprocess.run([sys.executable,str(W/'scripts/t2431/check.py'),'--elf',str(T/'corrupt.elf'),'--map',str(O/'harness.map'),'--harness','--output',str(T/'must-not-pass.json')],capture_output=True,text=True)
assert r.returncode!=0 and 'AssertionError: (17, 16)' in r.stderr
(O/'negative-test.json').write_text(json.dumps(dict(status='PASS_REJECT_CORRUPTED_TLS_IMMEDIATE',returncode=r.returncode,output_created=(T/'must-not-pass.json').exists()),indent=2)+'\n')
print('PASS corrupt TLS immediate rejected')
