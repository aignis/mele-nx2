"""Bind every emitted Switch row to the accepted F4-V1+T2592 ELF table."""
from pathlib import Path
import subprocess,struct,json,re,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2847';p=R/'out/t2643/switch.elf';d=p.read_bytes();assert hashlib.sha256(d).hexdigest()=='a7560d92cb6b665c592f2e8fb32ad5c32f91a46b4c6bff2f3d6ed299dd8ddd89'
syms={l.split()[-1]:int(l.split()[0],16) for l in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(l.split())==3};off=struct.unpack_from('<Q',d,32)[0];ent,n=struct.unpack_from('<HH',d,54);loads=[]
for i in range(n):
 typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',d,off+i*ent)
 if typ==1:loads.append((va,fs,pos))
def get(v,size):
 for va,fs,pos in loads:
  if va<=v and v+size<=va+fs:return d[pos+v-va:pos+v-va+size]
 raise AssertionError('unmapped')
source=(O/'dispatch_gen.c').read_text();rows=re.findall(r'\{ 0x([0-9a-f]+)ull, \(void \(\*\)\(void\)\)(_fn_0x[0-9a-f]+) \}',source);assert len(rows)==75320;sizes={l.split()[-1]:int(l.split()[1],16) for l in subprocess.check_output(['aarch64-linux-gnu-nm','-S',str(p)],text=True).splitlines() if len(l.split())==4};assert sizes['recomp_dispatch_rows']==75320*16
for i,(key,name) in enumerate(rows):assert struct.unpack('<QQ',get(syms['recomp_dispatch_rows']+16*i,16))==(int(key,16),syms[name])
(O/'switch-domain.json').write_text(json.dumps(dict(status='PASS',reference_sha256=hashlib.sha256(d).hexdigest(),rows=75320,all_keys_and_exact_symbol_targets_preserved=True,scope='Generated Switch lookup mapping equals accepted ELF; no candidate Switch ELF/NRO or physical run'),indent=2));print('SWITCH_FULL_DOMAIN_PASS')
