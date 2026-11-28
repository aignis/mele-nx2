"""ABI2 probe return must fail the ABI3 rebind contract."""
from pathlib import Path
import subprocess,json,signal
r=Path(__file__).resolve().parents[2];o=r/'out/t72_cpu/final/boundaries'
a=json.loads((o/'results.json').read_text());cmd=a['command'][:]
cmd=[('/home/icasula/e2-t72-all-in-one/runtime/switch/source/lift_fixed720_probe.S' if x==str(r/'runtime/switch/source/lift_fixed720_probe.S') else x) for x in cmd]
cmd[-1]=str(o/'negative');p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
p=subprocess.run(['qemu-aarch64-static','-cpu','max',str(o/'negative')],capture_output=True,text=True,timeout=30)
assert p.returncode==-signal.SIGTRAP,(p.returncode,p.stdout,p.stderr)
(o/'negative.json').write_text(json.dumps(dict(command=cmd,returncode=p.returncode,expected='SIGTRAP from stale x18 after TLS rebind'),indent=2));print('OLD_PROBE_REJECTED')
