import json,hashlib,subprocess,shutil
from pathlib import Path
R=Path(__file__).resolve().parents[2];O=R/'out/t976';O.mkdir(parents=True,exist_ok=True)
assert shutil.disk_usage('/mnt/c').free>20_000_000_000
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads(Path('/home/icasula/e1-t969-thor-elf/out/t969/manifest.json').read_text())
for o in m['objects']:assert sha(o['path'])==o['sha256']
cmd=['aarch64-linux-gnu-gcc','-O2','-g','-fno-omit-frame-pointer','-pthread','-I/home/icasula/e2-t897-equivalence/tests/t899','-c',str(R/'tests/t976/capture.c'),'-o',str(O/'capture.o')]
subprocess.run(cmd,check=True)
link=json.loads(Path('/home/icasula/e1-t969-thor-elf/out/t969/link-command.json').read_text())['command']
old=next(o['path'] for o in m['objects'] if o['path'].endswith('/capture.o'))
new=[str(O/'capture.o') if x==old else str(O/'lift-host-t976') if x==m['binary'] else '-Wl,-Map='+str(O/'link.map') if x.startswith('-Wl,-Map=') else x for x in link]
with (O/'link.log').open('w') as f:subprocess.run(new,stdout=f,stderr=subprocess.STDOUT,check=True)
(O/'build.json').write_text(json.dumps(dict(compile=cmd,link=new,binary_sha256=sha(O/'lift-host-t976'),parent_sha256=m['binary_sha256'],capture_sha256=sha(R/'tests/t976/capture.c'),objects_replaced=1,objects_unchanged=516),indent=2))
print(sha(O/'lift-host-t976'))
