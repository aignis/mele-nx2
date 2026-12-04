"""Reproduce audited T2595 contracts from immutable Git blobs, without production changes."""
from pathlib import Path
import subprocess,sys,json,hashlib
W=Path(__file__).resolve().parents[2]; B=Path('/tmp/me1-build/t3056');O=Path('/mnt/v/masseffect/me1-sw2/out/t3056');B.mkdir(parents=True,exist_ok=True);O.mkdir(parents=True,exist_ok=True)
PIN='7ef80ab78f452bf27c7e87fd7157eae975d463a1'
def git(*args):return subprocess.check_output(['git','--git-dir=/mnt/v/masseffect/me1-sw2/.git',*args])
paths=git('ls-tree','-r','--name-only',PIN,'runtime/switch/source','runtime/switch/test','runtime/bare','renderer/base133/layers/01','scripts/t2595').decode().splitlines();identity=[]
for name in paths:
 if not name.endswith(('.c','.h','.py','.cpp')):continue
 data=git('show',PIN+':'+name);p=B/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data);identity.append(dict(path=name,sha256=hashlib.sha256(data).hexdigest()))
# Run unchanged runtime tests and controlled CP/backend tests, through host ASan.
# Stop before cross compilation/downloads; no QEMU or physical claim.
s=(B/'scripts/t2595/test.py').read_text();s=s[:s.index("cross=B/'cross'")]
s=s.replace("B=Path('/tmp/me1-build/t2595-tests');O=P/'out/t2595/tests'","B=Path('/tmp/me1-build/t3056/build');O=P/'out/t3056'")
start=s.index("run('runtime-arm-compile'");end=s.index('for name,sources',start);s=s[:start]+s[end:]
(B/'scripts/t2595/test-host.py').write_text(s)
bank=Path('/mnt/v/masseffect/me1-sw2/out/t2567/bank/bank.cpp');bank_sha=hashlib.sha256(bank.read_bytes()).hexdigest()
p=subprocess.run([sys.executable,str(B/'scripts/t2595/test-host.py')],capture_output=True,text=True,timeout=240)
(O/'reuse.log').write_text(p.stdout+p.stderr);print(p.stdout,p.stderr[-2500:]);assert p.returncode==0
(O/'reuse.json').write_text(json.dumps(dict(task='T3056',status='PASS_LOCAL_REUSE',source_commit=PIN,materialized_blobs=identity,adaptations=['private build/output paths','host only; omit cross/QEMU stages','unchanged runtime assertions and backend controlled-tail assertions'],runner_sha256=hashlib.sha256(s.encode()).hexdigest(),limits='Controlled CP/Vulkan tail, not a production or physical integration'),indent=2)+'\n')


assert hashlib.sha256(bank.read_bytes()).hexdigest()==bank_sha
source=W/'scripts/t3056/ownership.cpp'
cmd=['clang++-19','-std=c++23','-O1','-g','-fsanitize=address,undefined','-pthread','-I'+str(B/'renderer/base133/layers/01'),str(source),'-o',str(B/'ownership')]
for label,command in [('ownership-compile',cmd),('ownership',[str(B/'ownership')])]:
 p=subprocess.run(command,capture_output=True,text=True,timeout=120)
 (O/(label+'.log')).write_text(p.stdout+p.stderr);assert p.returncode==0,(label,p.stderr)
 print('PASS',label,flush=True)
(O/'ownership.json').write_text(json.dumps(dict(status='PASS_LOCAL_ONLY',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),compile_command=cmd,baseline_controlled_bank_sha256=bank_sha,checks=['three queued CP tickets with repeated root/IB addresses','per-ticket retirement and registry cleanup','negative root-only copy detects corruption','last-reader resource lease model','live producer prevents speculative indirect copy'],limits=['Fake CP scheduler for ownership; runtime/backend banks separately exercise real wiring','Resource lease is a model, not interception of guest writes','No GPU/physical performance measurement']),indent=2)+'\n')
