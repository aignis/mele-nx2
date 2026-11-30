from pathlib import Path
import json,hashlib
O=Path('/mnt/v/masseffect/me1-sw2/out/122-memory-recovery-nosve')
i=json.loads((O/'identity-effective.json').read_text())
for k in ['NRO','ELF']:
 p=O/i[k]['name'];assert hashlib.sha256(p.read_bytes()).hexdigest()==i[k]['sha256']
assert 'RESULT: PASS' in (O/'check_nro.log').read_text()
assert json.loads((O/'qemu/result.json').read_text())['passed']
assert all('/t1417-unwinder-nosve/libgcc.a(unwind-dw2.o)' in l for l in (O/'unwinder-map.txt').read_text().splitlines())
print('T1422 VALIDATION PASS; ISA and review remain independent gates')
