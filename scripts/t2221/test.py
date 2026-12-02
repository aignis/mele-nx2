from pathlib import Path
import subprocess
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2221-runtime-trace');O.mkdir(exist_ok=True)
for mode in [0,1]:
 cmd=['gcc','-D_GNU_SOURCE','-std=c11','-O2','-pthread','-DLIFT_RUNTIME_TRACE='+str(mode),'-I'+str(W/'runtime/switch/source'),str(W/'scripts/t2221/test.c'),str(W/'runtime/switch/source/lift_sync.c'),'-o','/tmp/t2221-test-'+str(mode)]
 subprocess.run(cmd,check=True);subprocess.run(['/tmp/t2221-test-'+str(mode)],check=True)
 print('PASS mode',mode,flush=True)
