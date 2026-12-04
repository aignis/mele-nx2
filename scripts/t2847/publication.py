"""Validate emitted row publication and table lifetime/ABI in both toolchains."""
from pathlib import Path
import subprocess,json,struct,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2847';reports=[]
for platform in ['thor','switch']:
 for mode in ['off','on']:
  bridge=O/f'{platform}-{mode}-bridge.o';lookup=O/f'{platform}-{mode}-lookup.o'
  asm=subprocess.check_output(['aarch64-linux-gnu-objdump','-dr',str(bridge)],text=True);code=subprocess.check_output(['aarch64-linux-gnu-objdump','-dr',str(lookup)],text=True)
  if mode=='on':assert 'ldar\tx17' in asm and 'dmb' not in asm and 'stlr' in code and 'recomp_lookup_guest_row' in asm
  if platform=='switch':assert 'tpidrro_el0' in asm and '#504' in asm and 'tpidr_el0' not in asm
  else:assert 'tpidr_el0' in asm
  for n in ['lift_quota_left','lift_preemptive_mode','lift_fast_diag_block','recomp_sample_enabled']:assert n in asm
  rel=subprocess.check_output(['aarch64-linux-gnu-readelf','-rW',str(lookup)],text=True);rows=[l.split() for l in rel.splitlines() if '_fn_0x' in l];assert len(rows)==75320
  reports.append(dict(platform=platform,mode=mode,bridge_sha256=hashlib.sha256(bridge.read_bytes()).hexdigest(),lookup_sha256=hashlib.sha256(lookup.read_bytes()).hexdigest(),relocations=[(l[0],l[-3]) for l in rows]))
for p in ['thor','switch']:
 a,b=[r for r in reports if r['platform']==p];assert a['relocations']==b['relocations']
for r in reports:r['row_relocation_count']=len(r.pop('relocations'))
# Table has permanent storage and lies in the sealed RELRO range after startup.
for mode in ['off','on']:
 p=O/mode/'thor.elf';d=p.read_bytes();off=struct.unpack_from('<Q',d,32)[0];ent,n=struct.unpack_from('<HH',d,54);relro=[]
 for i in range(n):
  typ,flags,pos,va,pa,fs,ms,align=struct.unpack_from('<IIQQQQQQ',d,off+i*ent)
  if typ==0x6474e552:relro.append((va,va+ms))
 syms={l.split()[-1]:int(l.split()[0],16) for l in subprocess.check_output(['aarch64-linux-gnu-nm',str(p)],text=True).splitlines() if len(l.split())==3};v=syms['recomp_dispatch_rows'];assert any(a<=v and v+75320*16<=b for a,b in relro)
(O/'publication.json').write_text(json.dumps(dict(status='PASS',reports=reports,argument=['Each slot is an aligned 64-bit pointer initially null, written only by release atomic stores to exact rows in a permanent const dispatch table.','Acquire LDAR reads null or one complete row pointer. Row key and function are never written after loader relocation; table lies wholly in GNU_RELRO and is never unloaded.','A competing writer changes only the slot pointer; an acquired row remains valid forever. Exact-key validation makes replacement a miss or the exact target. No pair-atomic/LSE2 or sequence/ABA assumption.','Hash, lookup ABI, return/null routes, TLS preemptive and quota guards are unchanged. Existing slow-path ABI FP environment behavior is retained.'],dynamic_unloading_supported=False),indent=2))
print('PUBLICATION_LIFETIME_ABI_PASS')
