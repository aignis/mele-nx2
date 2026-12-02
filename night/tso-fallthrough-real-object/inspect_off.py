from pathlib import Path
import subprocess,hashlib,json,shutil,datetime
D=Path('/mnt/v/masseffect/me1-sw2/out/night-20261201/tso-fallthrough-real-object');T=Path('/tmp/me1-build/t1885');T.mkdir(parents=True,exist_ok=True)
s=Path('/home/icasula/e2-t1214-profiler/out/t1214/corpus/code_125.s');a='/opt/devkitpro/devkitA64/bin/aarch64-none-elf-as'
assert all(shutil.disk_usage(p).free>=40*1024**3 for p in ['/mnt/c','/mnt/v','/'])
print('source_tail',s.read_text().splitlines()[-8:])
cmd=[a,'-march=armv8.4-a','-o',str(T/'off.o'),str(s)]
r=subprocess.run(cmd,capture_output=True,text=True);print('exit',r.returncode,r.stderr[:1500]);
if r.returncode==0:
 sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
 print('OFF',sha(T/'off.o'),'original',sha(s.with_suffix('.o')))
(D/'off-first-cut.json').write_text(json.dumps(dict(command=cmd,exit=r.returncode,stderr=r.stderr,utc=datetime.datetime.now(datetime.timezone.utc).isoformat()),indent=2))
