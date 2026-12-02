"""Differential QEMU gate, original F1 Switch object vs scalar writer object."""
import fcntl
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path('/mnt/v/masseffect/me1-sw2')
out = root / 'out/t2087-light-bridge' / sys.argv[1][:8]
edge='--edges' in sys.argv
source = Path(__file__).with_name('edge_equivalence.c' if edge else 'equivalence.c')
prefix='edge-equivalence' if edge else 'equivalence'
baseline = root / 'out/t1958-rebuild/objects/runtime/sw_gnm_driver.o'
candidate = out / 'sw_gnm_driver.o'
renamed = out / 'candidate-test.o'
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-objcopy',
                '--redefine-sym', 'me1_gnm_dispatch=candidate_gnm_dispatch',
                '--redefine-sym', 'me1_gnm_flips=candidate_gnm_flips',
                '--redefine-sym', 'lift_pm4_execute_packet=candidate_pm4_execute_packet',
                str(candidate), str(renamed)], check=True)
binary = out / prefix
command = ['aarch64-linux-gnu-gcc','-O2','-fno-pie','-no-pie','-ffunction-sections',
           '-fdata-sections',str(source),str(baseline),str(renamed),
           '-Wl,--gc-sections,-Map,'+str(out/(prefix+'.map')),'-o',str(binary)]
p = subprocess.run(command, capture_output=True, text=True)
(out / (prefix+'-build.log')).write_text(p.stdout+p.stderr)
if p.returncode:
    raise SystemExit(p.stdout+p.stderr)
with open('/tmp/me1-build/qemu-bank.lock','w') as lock:
    fcntl.flock(lock,fcntl.LOCK_EX)
    q = subprocess.run(['qemu-aarch64-static','-cpu','max','-L','/usr/aarch64-linux-gnu',str(binary)],
                       capture_output=True,text=True,timeout=120)
(out / (prefix+'.log')).write_text(q.stdout+q.stderr)
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
report = dict(status='PASS' if q.returncode==0 else 'FAIL', returncode=q.returncode, command=command,
              inputs={str(p):sha(p) for p in (source,baseline,candidate,renamed,binary)},
              scope='Direct writer return, args and whole 128KiB arena equivalence; not bridge ABI or Horizon execution.')
(out / (prefix+'.json')).write_text(json.dumps(report,indent=2)+'\n')
print(q.stdout+q.stderr)
raise SystemExit(q.returncode)
