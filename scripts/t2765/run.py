from pathlib import Path
import subprocess,os,json,hashlib,time
R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2765';O.mkdir(exist_ok=True);data=O/'xdg-data';data.mkdir(exist_ok=True);exe=R/'out/t2732/replay-control';cap=R/'out/e3-windows-bank-20261124-0645/generic-flip_001.me1cap';sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(exe)=='68b0e8a03fe5d6ec9e88e78077586a679b0301ba75f8ad899877deb0cfeed050'
assert not (O/'result.json').exists(),'One execution already registered'
env=os.environ.copy();env['XDG_DATA_HOME']=str(data);cmd=[str(exe),str(cap),'0x55c20000'];start=time.time()
try:
 p=subprocess.run(cmd,cwd=O,env=env,capture_output=True,text=True,timeout=180);rc=p.returncode;stdout=p.stdout;stderr=p.stderr
except subprocess.TimeoutExpired as e:
 rc=124;stdout=e.stdout or b'';stderr=e.stderr or b'';stdout=stdout.decode(errors='replace')if isinstance(stdout,bytes)else stdout;stderr=(stderr.decode(errors='replace')if isinstance(stderr,bytes)else stderr)+'\nTIMEOUT after180s; process killed by subprocess.run'
r=dict(task='T2765',command=cmd,cwd=str(O),environment_override={'XDG_DATA_HOME':str(data)},configuration='Existing upstream path_util.cpp XDG_DATA_HOME support; persistent parent created before invocation',rc=rc,stdout=stdout,stderr=stderr,elapsed_seconds=time.time()-start,binary_sha256=sha(exe),capture_sha256=sha(cap),source_revision='5082522023725c724f4d724afa27830c0558408b',status='NATIVE_SMOKE_COMPLETED'if rc==0 else 'PARKED_AFTER_SINGLE_FAILED_RETRY',owners_reproduced=False,limits='Historical snapshot memory lacks resource versions per consumption; cannot reproduce temporal Owners frame3 or establish F4-22 lifetime correctness. No equivalence to integration3b45eac5 and no Switch performance attribution. No recompile, no expanded diagnosis.')
(O/'result.json').write_text(json.dumps(r,indent=2)+'\n');print(r['status'],'rc',rc);print(stderr[-1800:])
