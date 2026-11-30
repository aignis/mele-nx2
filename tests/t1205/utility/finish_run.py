from pathlib import Path
import subprocess,time
T=Path(__file__).resolve().parent;R=T.parents[2]
# A previous asynchronous corpus job owns the build; do not start another.
while not (R/'out/t1205/utility/corrected/manifest.json').exists():time.sleep(2)
for script in ['link_corrected.py','link_filtered.py']:
 subprocess.run(['python3',str(T/script)],check=True)
subprocess.run(['python3',str(T/'run.py'),'--attempt','helper100','--mode','filtered','--hz','100'],check=True)
