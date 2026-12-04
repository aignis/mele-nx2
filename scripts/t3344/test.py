import subprocess,tarfile,io,json,hashlib,time
from pathlib import Path
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t3344';O.mkdir(exist_ok=True);B=Path('/tmp/me1-build/t3344-test');B.mkdir(parents=True,exist_ok=True);G=['git','--git-dir='+str(R/'.git')];c=subprocess.check_output(G+['rev-parse','e1/t3344-image-timeout'],text=True).strip()
paths=['runtime/switch/source/lift_capture_exit.c','runtime/switch/source/lift_capture_exit.h','runtime/switch/source/lift_session.h','scripts/t3344/bank.c']
for p in paths:
 d=B/p;d.parent.mkdir(parents=True,exist_ok=True);d.write_bytes(subprocess.check_output(G+['show',c+':'+p]))
cmd=['aarch64-linux-gnu-gcc','-std=c11','-D_GNU_SOURCE','-O1','-g','-pthread','-I'+str(B/'runtime/switch/source'),str(B/'scripts/t3344/bank.c'),'-o',str(B/'bank')];p=subprocess.run(cmd,capture_output=True,text=True);(O/'compile.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
results=[]
for case in ['absent','late','claimed','failure','race','claim-race']:
 d=O/(case+'-'+str(time.time_ns()));d.mkdir();p=subprocess.run(['qemu-aarch64-static','-L','/usr/aarch64-linux-gnu',str(B/'bank'),case],cwd=d,capture_output=True,text=True,timeout=20);(d/'qemu.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stdout+p.stderr;print(p.stdout.strip());results.append(dict(case=case,path=str(d),output=p.stdout.strip()))
(O/'tests.json').write_text(json.dumps(dict(status='PASS',commit=c,cases=results,sources={p:hashlib.sha256((B/p).read_bytes()).hexdigest()for p in paths},limits=['Runtime state machine, file writers and polling under ARM64 QEMU; no Vulkan execution.','Expiry retires only unclaimed images; an active callback remains owned and cannot be forcibly terminated without renderer cooperation.']),indent=2))
