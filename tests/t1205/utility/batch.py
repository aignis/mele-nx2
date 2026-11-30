from pathlib import Path
import subprocess
t=Path(__file__).resolve().parent
for name,mode,hz in [("original2","reference",1),("off1","off",1),("on1","on",1),("on100","on",100)]:
 subprocess.run(["python3",str(t/"run.py"),"--attempt",name,"--mode",mode,"--hz",str(hz)],check=True)
