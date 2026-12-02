from pathlib import Path
import subprocess,hashlib,json
D=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/tso-fallthrough-real-object');T=Path('/tmp/me1-build/t1885')
ns={};p=D.parent/'tso-fallthrough-real-site/analyze.py';exec(p.read_text().split('src=Path(')[0],ns);ELF=ns['ELF']
s=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus/code_125.s');old=ELF(s.with_suffix('.o'));off=ELF(T/'off.o')
for i,n in enumerate(old.names):
 j=off.names.index(n);a=old.data(i);b=off.data(j)
 if a!=b:print('DIFFERENCE',n,len(a),len(b),'first',next((k for k in range(min(len(a),len(b))) if a[k]!=b[k]),None))
cmd=['/usr/bin/aarch64-linux-gnu-as','-march=armv8.4-a','-o',str(T/'off242.o'),str(s)];r=subprocess.run(cmd,capture_output=True,text=True);print(r.returncode,r.stderr[:500]);print('OFF242',hashlib.sha256((T/'off242.o').read_bytes()).hexdigest())
(D/'off-second-cut.json').write_text(json.dumps(dict(command=cmd,exit=r.returncode,sha256=hashlib.sha256((T/'off242.o').read_bytes()).hexdigest()),indent=2))
