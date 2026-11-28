from pathlib import Path
import subprocess,time,sys
r=Path(__file__).resolve().parents[1];c=sys.argv[1];target='77b-context-ME1' if c=='77b' else '80b-cpu-combined-ME1';o=r/f'out/t{c}'
for _ in range(180):
 if 'CLEAN_LINK_EXACT_OBJECTS_PASS' in (r/f'link-{c}.log').read_text():break
 time.sleep(1)
else:raise RuntimeError('clean link not completed')
def run(cmd,name):
 with (o/(name+'.log')).open('w') as f:subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,check=True)
validator=subprocess.Popen(['python3',str(r/'scripts/validate_runtime_b.py'),c],stdout=(o/'validator-driver.log').open('w'),stderr=subprocess.STDOUT)
isa=subprocess.Popen(['python3','/home/icasula/e2-t80-nro80/scripts/t80_audit_isa.py',str(r/f'runtime/switch/build-{target}/{target}-nx2.elf'),str(o/'isa.json')],stdout=(o/'isa-driver.log').open('w'),stderr=subprocess.STDOUT)
run(['python3',str(r/f'tests/t344_nro33/build_host{c}.py'),str(o/'qemu-build')],'qemu-build-driver')
assert validator.wait()==0;assert isa.wait()==0
print('READY_QEMU',flush=True)
