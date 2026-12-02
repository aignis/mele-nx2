"""Run specific #5796 bank and four provenance-producing Switch compilations."""
import pathlib,subprocess
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2162-mapped-ranges');R=O/'source'
subprocess.run(['python3',str(R/'scripts/t2162/bank.py'),str(R),str(O/'bank')],check=True)
p=R/'scripts/t2040/build.py'
s=p.read_text(encoding='utf-8-sig').replace('t2040-f2-first-page','t2162-mapped-ranges').replace('/tmp/me1-build/t2040','/tmp/me1-build/t2162').replace("task='T2040'","task='T2162'")
s='\n'.join(line for line in s.splitlines() if not line.startswith("subprocess.run(['python3',str(R/'scripts/t2040/bank.py')"))
exec(compile(s,str(p),'exec'))
