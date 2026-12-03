"""Recover the existing T2561 recipe at its exact source revision; preserve each object."""
from pathlib import Path
import subprocess,sys
W=Path(__file__).resolve().parents[2];R=Path('/mnt/v/masseffect/me1-sw2');O=R/'out/t2708';O.mkdir(exist_ok=True)
s=subprocess.check_output(['git','-C',str(R),'show','34177d6a:scripts/t2561/build.py'],text=True)
s=s.replace("B=Path('/tmp/me1-build/t2561');O=R/'out/t2561'", "B=Path('/tmp/me1-build/t2708');O=R/'out/t2708'")
s=s.replace("commit=git('rev-parse','HEAD').decode().strip()", "commit='5082522023725c724f4d724afa27830c0558408b'")
# Historical recipe rewrites original paths into B; source/headers remain its established transformations.
s=s.replace("if p.returncode==0:job['output']=dict(path=str(obj),sha256=sha(obj))", """if p.returncode==0:
  dest=O/'objects'/obj.relative_to(B);dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(obj,dest)
  job['output']=dict(path=str(obj),sha256=sha(obj),persistent=str(dest))""")
(O/'recovered-build.py').write_text(s)
subprocess.run([sys.executable,str(O/'recovered-build.py')],check=True)
