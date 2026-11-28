from pathlib import Path
import subprocess,runpy,sys,json
r=Path(__file__).resolve().parents[2];out=r/'out/t868/regression-final';out.mkdir(parents=True,exist_ok=False)
original=subprocess.run;commands=[]
def run(cmd,*a,**kw):
    if isinstance(cmd,list) and cmd[0]=='aarch64-linux-gnu-gcc':cmd=[cmd[0],'-DLIFT_BOUNDARY_DIAG',*cmd[1:]]
    commands.append(cmd)
    return original(cmd,*a,**kw)
subprocess.run=run
for script in ['run_context.py','run_boundaries.py','run_hle.py','run_indirect.py']:
    sys.argv=[str(r/'tests/t823'/script)]
    if script=='run_hle.py':sys.argv += [str(out/'hle'),'/home/icasula/e2-t735-nro70-audio-observable/out/codex-imports/final']
    runpy.run_path(sys.argv[0],run_name='__main__')
(out/'regression-commands.json').write_text(json.dumps(commands,indent=2))
