from pathlib import Path
import subprocess,sys,json
r=Path(__file__).resolve().parents[3]
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
cmd=['g++','-std=c++20','-O2','-pthread','-Wall','-Wextra','-Werror','-Wno-misleading-indentation','-I'+str(r/'renderer/switch_videocore/include'),str(r/'tests/t577/nro55/cpu_trace.cpp'),'-o',str(out/'cpu-trace')]
subprocess.run(cmd,check=True)
with (out/'pc.log').open('w') as f:subprocess.run([str(out/'cpu-trace')],stdout=f,check=True,timeout=20)
print((out/'pc.log').read_text())
