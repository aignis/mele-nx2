"""Run equivalence, both literal registration paths and six Switch consumers."""
import pathlib,subprocess
O=pathlib.Path('/mnt/v/masseffect/me1-sw2/out/t2154-bucket-entry');R=O/'source'
for path,args,dest in [('t2040',[],'bank'),('t2154',[],'registration-switch'),('t2154',['--linux'],'registration-linux')]:
    subprocess.run(['python3',str(R/'scripts'/path/'bank.py'),str(R),str(O/dest),*args],check=True)
p=R/'scripts/t2040/build.py'
s=p.read_text(encoding='utf-8-sig').replace('t2040-f2-first-page','t2154-bucket-entry').replace('/tmp/me1-build/t2040','/tmp/me1-build/t2154').replace("task='T2040'","task='T2154'")
s='\n'.join(line for line in s.splitlines() if not line.startswith("subprocess.run(['python3',str(R/'scripts/t2040/bank.py')"))
exec(compile(s,str(p),'exec'))
