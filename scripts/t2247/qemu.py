from pathlib import Path
import subprocess,datetime
W=Path(__file__).resolve().parents[2];O=Path('/mnt/v/masseffect/me1-sw2/out/t2247-trace-controller')/('qemu-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));O.mkdir();exe='/tmp/me1-build/t2247/qemu-controller'
subprocess.run(['aarch64-linux-gnu-gcc','-static','-O2','-Wall','-Wextra','-Werror','-DLIFT_RUNTIME_TRACE=1','-I'+str(W/'runtime/switch/source'),str(W/'runtime/switch/source/lift_trace_capture.c'),str(W/'scripts/t2247/qemu.c'),'-o',exe],check=True)
with (O/'test.log').open('w') as f:subprocess.run(['qemu-aarch64-static',exe,str(O)],stdout=f,stderr=subprocess.STDOUT,check=True,timeout=60)
subprocess.run(['python3',str(W/'scripts/t2235/analyze.py'),str(O/'trace-abi2.json'),'--records-bin',str(O/'trace-abi2.bin'),'--out',str(O/'analysis.json')],check=True)
print('QEMU portable controller PASS; ABI2 double; host bank covers real MPSC ring')
