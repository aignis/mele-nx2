"""Fresh audio QEMU gate from exact hash-bound bank sources; no game/device launch."""
from pathlib import Path
import subprocess,hashlib,json,shutil
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');C=R/'out/t2423-audio-order';O=R/'out/t2438-qemu';B=Path('/tmp/me1-build/t2438/qemu')
O.mkdir(exist_ok=True);B.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
prior=json.loads((C/'bank.json').read_text());v=json.loads((W/'metadata/tasks/T2423/verification.json').read_text());assert sha(C/'bank.json')==v['bank_sha256'];assert prior['status']=='PASS'
for n,h in prior['sources'].items():assert sha(C/n)==h;shutil.copyfile(C/n,B/n)
rows=[]
for mode,cc in [('native','gcc'),('arm','aarch64-linux-gnu-gcc')]:
 cmd=[cc,'-static','-O2','-pthread',str(B/'bank.c'),str(B/(mode+'.S')),'-o',str(B/mode)]
 if mode=='arm':cmd+=['-march=armv8.4-a+rcpc+lse','-mno-outline-atomics']
 subprocess.run(cmd,check=True,capture_output=True)
 command=[str(B/mode)] if mode=='native' else ['qemu-aarch64-static','-cpu','max',str(B/mode)]
 p=subprocess.run(command,capture_output=True,text=True,timeout=60);assert p.returncode==0,(mode,p.stderr);assert p.stdout=='PASS sites=11 states=1408 stop_control_sample_cycles=12000\n'
 rows.append(dict(mode=mode,compile=cmd,command=command,stdout=p.stdout,binary_sha256=sha(B/mode)))
x=dict(task='T2438',status='PASS_FRESH_AUDIO_QEMU_NATIVE',sources=prior['sources'],prior_bank_sha256=sha(C/'bank.json'),results=rows,limits=['Directed 11-site audio bank only; unchanged corpus gates inherited by selected hash','Functional equivalence, not physical weak-memory proof or whole-game execution'])
(O/'verification.json').write_text(json.dumps(x,indent=2)+'\n');print(x['status'])
