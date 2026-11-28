from pathlib import Path
import subprocess,json,signal
r=Path(__file__).resolve().parents[2];o=r/'out/t72_cpu/final/fast-reentry';result=json.loads((o/'results.json').read_text())
s=(o/'trampoline.S').read_text();assert s.count('    blr x16\n    LIFT_REFRESH_CONTEXT')==1
mutant=o/'no-fast-refresh.S';mutant.write_text(s.replace('    blr x16\n    LIFT_REFRESH_CONTEXT','    blr x16',1))
cmd=[str(mutant) if x==str(o/'trampoline.S') else x for x in result['command']];cmd[-1]=str(o/'negative')
x=subprocess.run(cmd,capture_output=True,text=True);assert x.returncode==0,x.stderr
x=subprocess.run(['qemu-aarch64-static','-cpu','max',str(o/'negative')],capture_output=True,text=True,timeout=30);assert x.returncode==-signal.SIGTRAP,(x.returncode,x.stdout,x.stderr)
(o/'negative.json').write_text(json.dumps(dict(command=cmd,returncode=x.returncode,expected='SIGTRAP on missing FAST_HLE host-return refresh'),indent=2));print('FAST_REFRESH_NEGATIVE_DETECTED')
