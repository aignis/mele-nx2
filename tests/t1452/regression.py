from pathlib import Path
import subprocess,json,re
R=Path(__file__).resolve().parents[2];O=R/'out/t1452';T=Path(__file__).resolve().parent
old=Path('/mnt/v/masseffect/me1-sw2/out/124-terminal-runtime/source/lift_terminal_record.c')
d=O/'regression';d.mkdir(exist_ok=True)
def run(c):subprocess.run(c,check=True,capture_output=True,text=True)
flags=['-O2','-pthread','-D__SWITCH__','-I'+str(R/'tests/t1446/mock'),'-I'+str(R/'runtime/switch/source'),'-I'+str(T/'formatter')]
run(['gcc',*flags,'-c',str(old),'-o',str(d/'old.o')])
run(['g++',*flags,'-std=c++17',str(T/'fixture.cpp'),str(d/'old.o'),str(O/'host/sdk.o'),'-o',str(d/'old')])
log=d/'old.log';log.unlink(missing_ok=True);run([str(d/'old'),str(log),'1','0'])
row=next(x for x in log.read_text().splitlines() if ' event=heartbeat ' in x)
missing=[k for k in ('gc_total','gc_host','gc_legacy') if k+'=' not in row]
assert missing==['gc_total','gc_host','gc_legacy']
assert 'heap_region_size_interpretation=virtual_region_not_allocator_free' not in row
(O/'regression.json').write_text(json.dumps(dict(status='PASS regression reproduced',original_source=str(old),missing_fields=missing,old_interpretation_truncated=True),indent=2)+'\n')
print('Original loses all three GC groups; corrected host/QEMU preserves all fields')
