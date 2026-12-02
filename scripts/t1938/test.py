"""QEMU root-isolation regression: every filesystem operation is wrapped."""
from pathlib import Path
import subprocess,sys,json,hashlib
R=Path('/mnt/v/masseffect/me1-sw2');W=Path('/mnt/v/masseffect/wt-e1-native-compose');D=W/'scripts/t1938';O=R/'out/t1938-thor-savedata';T=Path('/tmp/me1-build/t1938');C=sys.argv[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
inputs=[]
for n in ['roots_test.c','platform.c']:
 p=D/n;blob=subprocess.check_output(['git','-C',str(R),'show',C+':scripts/t1938/'+n]);assert sha(p)==hashlib.sha256(blob).hexdigest();inputs.append(dict(path='scripts/t1938/'+n,sha256=sha(p),commit=C))
cmd=['aarch64-linux-gnu-gcc','-static','-O1','-g',str(D/'platform.c'),str(D/'roots_test.c'),'-Wl,--wrap=mkdir','-o',str(T/'roots-test')]
p=subprocess.run(cmd,capture_output=True,text=True);assert p.returncode==0,p.stderr
q=subprocess.run(['qemu-aarch64-static',str(T/'roots-test')],capture_output=True,text=True,timeout=10);(O/'roots-test.log').write_text(q.stdout+q.stderr);assert q.returncode==0,(q.returncode,q.stderr)
(O/'roots-test.json').write_text(json.dumps(dict(task='T1938',status='PASS_ROOT_ISOLATION_QEMU',inputs=inputs,command=cmd,compiler=subprocess.check_output(['aarch64-linux-gnu-gcc','--version'],text=True),test_sha256=sha(T/'roots-test'),log_sha256=sha(O/'roots-test.log'),returncode=q.returncode,real_filesystem_access=False),indent=2)+'\n');print(q.stdout)
