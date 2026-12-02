"""Run the portable runtime lifecycle/concurrency bank as AArch64 under QEMU."""
from pathlib import Path
import subprocess
W=Path(__file__).resolve().parents[2]
cmd=['aarch64-linux-gnu-gcc','-static','-pthread','-O2','-D_GNU_SOURCE','-DLIFT_RUNTIME_TRACE=1','-I'+str(W/'runtime/switch/source'),str(W/'scripts/t2221/test.c'),str(W/'runtime/switch/source/lift_sync.c'),'-o','/tmp/t2221-a64-test']
subprocess.run(cmd,check=True)
subprocess.run(['qemu-aarch64-static','/tmp/t2221-a64-test'],check=True)
print('PASS AArch64 QEMU lifecycle/concurrency; not Horizon SVC execution')
