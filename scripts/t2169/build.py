"""Run exact bank and compile all four real Switch consumers with receipts."""
import pathlib,subprocess,json,hashlib
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2169-periodic-submit');R=O/'source'
subprocess.run(['python3',str(R/'scripts/t2169/bank.py'),str(R)],check=True)
p=R/'scripts/t2040/build.py'
s=p.read_text(encoding='utf-8-sig').replace('t2040-f2-first-page','t2169-periodic-submit').replace('/tmp/me1-build/t2040','/tmp/me1-build/t2169').replace("task='T2040'","task='T2169'")
s='\n'.join(line for line in s.splitlines() if not line.startswith("subprocess.run(['python3',str(R/'scripts/t2040/bank.py')"))
exec(compile(s,str(p),'exec'))
objects=json.loads((O/'objects.json').read_text())
archive=O/'libt2169-consumers.a'
subprocess.run(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','rcs',str(archive),*[r['path'] for r in objects['objects']]],check=True)
(O/'archive.json').write_text(json.dumps(dict(path=str(archive),sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),members=subprocess.check_output(['/opt/devkitpro/devkitA64/bin/aarch64-none-elf-ar','t',str(archive)],text=True).splitlines()),indent=2))
